import asyncio
import logging

from langchain.agents import create_agent
from langchain_core import messages
from langchain_openai import ChatOpenAI

from app.core.settings import settings
from app.prompts.orquestador_system_prompt import ORQUESTADOR_SYSTEM_PROMPT, SYSTEM_PROMPT_PRUEBAS
from app.services.publisher import EventPublisher

logger = logging.getLogger(__name__)


class Agents_Handler:
    agent_orquestador = create_agent(
        ChatOpenAI(
            model="gpt-5.2",
            api_key=settings.OPENAI_API_KEY,
        ),
        # tools=tools,
        system_prompt=SYSTEM_PROMPT_PRUEBAS,
        name="orquestador_agent",
    )

    async def run_agent_orquestador(self, run_id: str) -> None:
        """
        Punto de entrada del agente. Llamado como asyncio.create_task().

        El agente:
        1. Emite eventos de progreso en cada paso
        2. Hace streaming chunk a chunk del LLM
        3. Emite done() al terminar (o error() si falla)
        """
        pub = EventPublisher(run_id)

        try:
            logger.info(f"[{run_id}] Agent started.")
            await asyncio.sleep(15)  # Simula un paso inicial

            await pub.progress("Analizando tu documento...")

            for chunk in self.agent_orquestador.stream({
                "messages": [{
                        "role": "user",
                        "content": [
                            {"type": "text", "text": "Hola como estas?"}
                        ]
                    },
                ]
            }, stream_mode="values"):
                # Each chunk contains the full state at that point
                latest_message = chunk["messages"][-1]
                if latest_message.content:
                    if isinstance(latest_message, messages.HumanMessage):
                        await pub.chunk(f"User: {latest_message.content}")
                    elif isinstance(latest_message, messages.AIMessage):
                        await pub.chunk(f"Agent: {latest_message.content}")
                elif latest_message.tool_calls:
                    for tc in latest_message.tool_calls:
                        await pub.tool_call(tool_name=tc['name'])
                    # print(f"Calling tools: {[tc['name'] for tc in latest_message.tool_calls]}")

            await pub.done()
            logger.info(f"[{run_id}] Agent finished.")

        except Exception as e:
            logger.error(f"[{run_id}] Agent error: {e}", exc_info=True)
            await pub.error(f"Agent error: {str(e)}")
            await pub.done()
