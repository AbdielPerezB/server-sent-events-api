import json
import logging
from app.core.events import AgentEvent
from app.core.redis import redis_manager
from app.core.settings import settings

logger = logging.getLogger(__name__)


class EventPublisher:
    """
    Usado por el agente para publicar eventos al canal Redis de un run.
    Cada run tiene su propio canal: 'run:{run_id}'
    """

    def __init__(self, run_id: str):
        self.run_id = run_id
        self.channel = f"run:{run_id}"

    async def emit(self, event: AgentEvent) -> None:
        try:
            payload = event.model_dump_json()
            await redis_manager.client.publish(self.channel, payload)
        except Exception as e:
            logger.error(f"[{self.run_id}] Failed to publish event: {e}")
            raise

    async def progress(self, message: str) -> None:
        await self.emit(AgentEvent.progress(message))

    async def chunk(self, text: str) -> None:
        await self.emit(AgentEvent.chunk(text))

    async def tool_call(self, tool_name: str, args: dict = {}) -> None:
        await self.emit(AgentEvent.tool_call(tool_name, args))

    async def error(self, message: str) -> None:
        await self.emit(AgentEvent.error(message))

    async def done(self) -> None:
        await self.emit(AgentEvent.done())