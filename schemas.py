from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict
from settings import DEFAULT_MODEL

class ChatCreate(BaseModel):
    title: str = "Новый чат"
    model: str = DEFAULT_MODEL

class ChatOut(BaseModel):
    id: int
    title: str
    model_type: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class MessageCreate(BaseModel):
    content: str
    model: str = DEFAULT_MODEL

class MessageOut(BaseModel):
    id: int
    role: str
    content: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)
    tokens_in: int
    tokens_out: int
    cost_rub: float

class LoginRequest(BaseModel):
    username: str
    password: str

class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
