from pydantic import BaseModel
from typing import Optional, List


class ProviderStatus(BaseModel):
    name: str
    is_active: bool
    model: Optional[str] = None


class ProviderListResponse(BaseModel):
    providers: List[ProviderStatus]
    preferred: str


class ProviderUpdateRequest(BaseModel):
    preferred_provider: Optional[str] = None
    groq_api_key: Optional[str] = None
    openrouter_api_key: Optional[str] = None
    openai_api_key: Optional[str] = None
    gemini_api_key: Optional[str] = None


class ProviderTestRequest(BaseModel):
    provider: str  # groq | openrouter | openai | gemini
    api_key: Optional[str] = None  # if not provided, uses stored key


class ProviderTestResponse(BaseModel):
    success: bool
    message: str
    provider: str
    model: Optional[str] = None
