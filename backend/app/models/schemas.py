"""Request bodies accepted by the API."""
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    conversation_id: str | None = Field(default=None, max_length=64)


class PreferencesUpdate(BaseModel):
    model: str | None = Field(default=None, min_length=1, max_length=120)
    general_model: str | None = Field(default=None, min_length=1, max_length=120)
    top_k: int | None = Field(default=None, ge=1, le=8)
    min_similarity: float | None = Field(default=None, ge=0, le=0.9)
    general_answers: bool | None = None
