from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict

class ChatCreate(BaseModel):
    title: str = "Новый чат"
    model_type: Literal["chat", "code"] = "chat"

class ChatOut(BaseModel):
    id: int
    title: str
    model_type: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class MessageCreate(BaseModel):
    content: str
    model_type: Literal["chat", "code"] | None = None

class MessageOut(BaseModel):
    id: int
    role: str
    content: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)
