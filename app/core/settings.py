from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    APP_NAME: str = "Corrector de textos IA - Buholegal"

    # Redis
    REDIS_URL: str = "redis://localhost:6379"
    REDIS_MAX_CONNECTIONS: int = 100

    # SSE
    SSE_HEARTBEAT_INTERVAL: int = 15  # seconds — keeps connection alive through proxies
    SSE_MAX_QUEUE_SIZE: int = 100     # max buffered events per connection

    # Agent
    RUN_TTL_SECONDS: int = 3600      # Redis key TTL for a run (1 hour)

    # CORS
    CORS_ORIGINS: List[str] = ["*"]
    OPENAI_API_KEY: str = "key_can_not_read_from_env"


    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()