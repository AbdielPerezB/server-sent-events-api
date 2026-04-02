from pydantic import BaseModel


class ChatRequest(BaseModel):
    prompt: str
    system: str = ""  # system prompt opcional


class ChatResponse(BaseModel):
    run_id: str
    stream_url: str
    status: str
