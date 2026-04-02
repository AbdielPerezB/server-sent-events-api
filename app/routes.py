import asyncio
import logging
import uuid
from typing import AsyncGenerator

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app.agents.agents_handler import Agents_Handler
from app.core.settings import settings
from app.core.events import AgentEvent, EventType
from app.core.redis import redis_manager
from app.schemas.request_response_schemas import ChatRequest, ChatResponse

router = APIRouter()
logger = logging.getLogger(__name__)

@router.post("/chat", response_model=ChatResponse)
async def start_chat(body: ChatRequest):
    """
    Inicia una sesión del agente y devuelve el run_id para conectarse al stream.

    El agente arranca como asyncio.create_task() — no bloquea este endpoint.
    El cliente debe conectarse a /chat/{run_id}/stream inmediatamente.
    """
    # if not body.prompt.strip():
    #     raise HTTPException(status_code=422, detail="El prompt no puede estar vacío.")

    run_id = str(uuid.uuid4())

    # Lanza el agente en background — asyncio gestiona la concurrencia
    handler = Agents_Handler()
    asyncio.create_task(
        handler.run_agent_orquestador(run_id),
        name=f"agent-{run_id}",
    )

    logger.info(f"[{run_id}] Chat started.")

    return ChatResponse(
        run_id=run_id,
        stream_url=f"/api/chat/{run_id}/stream",
        status = "running",
    )


@router.get("/chat/{run_id}/stream")
async def stream_chat(run_id: str, request: Request):
    """
    Endpoint SSE. El cliente se conecta aquí y recibe eventos en tiempo real.

    Implementación con Queue compartida entre el lector de Redis y el generador SSE.
    Esto permite inyectar heartbeats sin interferir con el flujo de mensajes.

    Eventos SSE emitidos:
      data: {"type": "progress", "content": "..."}
      data: {"type": "chunk",    "content": "..."}
      data: {"type": "tool_call","content": "...", "metadata": {...}}
      data: {"type": "error",    "content": "..."}
      data: {"type": "done"}
      : ping  (heartbeat, invisible para el cliente)
    """

    async def event_generator() -> AsyncGenerator[str, None]:
        queue: asyncio.Queue[str | None] = asyncio.Queue(
            maxsize=settings.SSE_MAX_QUEUE_SIZE
        )
        #La queue es una lista FIFO en memoria. Acepta strings o None. El None es una convención que usamos como señal de "ya terminó, cierra el stream". El maxsize evita que si el agente es muy rápido y el cliente lento, la queue crezca infinitamente y consuma RAM.
        
        channel = f"run:{run_id}"
        pubsub = redis_manager.pubsub()

        async def redis_reader():
            """Lee mensajes de Redis y los encola."""
            try:
                await pubsub.subscribe(channel)
                async for message in pubsub.listen():
                    if message is None:
                        continue
                    raw = message.get("data") #data es el formato interno de Redis
                    if not raw:
                        continue
                    data = raw.decode() if isinstance(raw, bytes) else raw #Lo decodifica de bytes a string si hace falta
                    logger.info(f"[{run_id}] Redis message: {data[:100]}...") #Loguea los primeros 100 caracteres del mensaje para no saturar logs
                    await queue.put(data)

                    # Si es done o error, señalamos el fin con None
                    try:
                        event = AgentEvent.model_validate_json(data)
                        if event.type in (EventType.DONE, EventType.ERROR):
                            await queue.put(None)
                            break
                    except Exception:
                        pass
            except asyncio.CancelledError:
                pass
            finally:
                await pubsub.unsubscribe(channel)
                await pubsub.aclose()

        async def heartbeat():
            """Encola un ping SSE periódicamente."""
            try:
                while True:
                    await asyncio.sleep(settings.SSE_HEARTBEAT_INTERVAL)
                    await queue.put(": ping\n\n")
            except asyncio.CancelledError:
                pass

        reader_task = asyncio.create_task(redis_reader())
        heartbeat_task = asyncio.create_task(heartbeat())

        try:
            while True:
                # Detecta desconexión del cliente
                if await request.is_disconnected():
                    logger.info(f"[{run_id}] Client disconnected.")
                    break

                try:
                    item = await asyncio.wait_for(queue.get(), timeout=1.0)
                except asyncio.TimeoutError:
                    continue

                if item is None:
                    # Señal de fin del agente
                    break

                # Heartbeat ya viene formateado, eventos necesitan prefijo SSE
                if item.startswith(":"):
                    yield item
                else:
                    yield f"data: {item}\n\n"

        finally:
            reader_task.cancel()
            heartbeat_task.cancel()
            await asyncio.gather(reader_task, heartbeat_task, return_exceptions=True)
            logger.info(f"[{run_id}] SSE stream closed.")

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",  # deshabilita buffering en nginx
            "Connection": "keep-alive",
        },
    )