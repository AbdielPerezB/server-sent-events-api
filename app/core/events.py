from enum import Enum
from typing import Any
from pydantic import BaseModel


class EventType(str, Enum):
    PROGRESS = "progress"   # paso del agente (ej: "Buscando información...")
    CHUNK = "chunk"         # chunk del LLM
    TOOL_CALL = "tool_call" # el agente llamó a una herramienta
    ERROR = "error"         # error recuperable, el stream sigue
    DONE = "done"           # stream terminado


class AgentEvent(BaseModel):
    type: EventType
    content: str = ""
    metadata: dict[str, Any] = {}

    def to_sse(self) -> str:
        """Serializa al formato SSE: 'data: {...}\\n\\n'"""
        return f"data: {self.model_dump_json()}\n\n"

    @classmethod
    def progress(cls, message: str) -> "AgentEvent":
        return cls(type=EventType.PROGRESS, content=message)

    @classmethod
    def chunk(cls, text: str) -> "AgentEvent":
        return cls(type=EventType.CHUNK, content=text)

    @classmethod
    def tool_call(cls, tool_name: str, args: dict = {}) -> "AgentEvent":
        return cls(type=EventType.TOOL_CALL, content=tool_name, metadata=args)

    @classmethod
    def error(cls, message: str) -> "AgentEvent":
        return cls(type=EventType.ERROR, content=message)

    @classmethod
    def done(cls) -> "AgentEvent":
        return cls(type=EventType.DONE)