from pydantic import BaseModel
from typing import Optional, List, Any
from datetime import datetime


class ChatAskRequest(BaseModel):
    question: str


class KeyNumber(BaseModel):
    label: str
    value: Any


class ChatResponse(BaseModel):
    answer: str
    key_numbers: Optional[List[KeyNumber]] = None
    suggested_chart: Optional[dict] = None


class ChatMessageResponse(BaseModel):
    id: int
    dataset_id: int
    user_id: Optional[int] = None
    role: str
    content: str
    suggested_chart: Optional[str] = None
    key_numbers: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True
