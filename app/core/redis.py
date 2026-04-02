import logging
import redis.asyncio as aioredis
from redis.asyncio import ConnectionPool

from app.core.settings import settings

logger = logging.getLogger(__name__)


class RedisManager:
    """
    Manages a single async Redis connection pool shared across the app.
    Each SSE stream creates its own pubsub instance from this pool.
    """

    def __init__(self):
        self._pool: ConnectionPool | None = None
        self._client: aioredis.Redis | None = None

    async def connect(self):
        self._pool = aioredis.ConnectionPool.from_url(
            settings.REDIS_URL,
            max_connections=settings.REDIS_MAX_CONNECTIONS,
            decode_responses=False,
        )
        self._client = aioredis.Redis(connection_pool=self._pool)

    async def disconnect(self):
        if self._client:
            await self._client.aclose()
        if self._pool:
            await self._pool.aclose()

    async def ping(self) -> bool:
        try:
            return await self._client.ping()
        except Exception:
            return False

    @property
    def client(self) -> aioredis.Redis:
        if not self._client:
            raise RuntimeError("Redis not connected. Did lifespan run?")
        return self._client

    def pubsub(self) -> aioredis.client.PubSub:
        """Returns a new PubSub instance for a single SSE stream."""
        return self._client.pubsub(ignore_subscribe_messages=True)


redis_manager = RedisManager()