from pydantic import BaseModel
from typing import Optional, List, Any
from datetime import datetime


class DashboardResponse(BaseModel):
    id: int
    dataset_id: int
    user_id: Optional[int] = None
    title: str
    layout_config: Optional[str] = None
    stat_cards_config: Optional[str] = None
    global_filters: Optional[str] = None
    ai_narrative: Optional[str] = None
    is_public: bool
    share_token: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class DashboardGenerateRequest(BaseModel):
    dataset_id: int


class DashboardLayoutUpdate(BaseModel):
    layout_config: str  # JSON string of react-grid-layout positions


class DashboardTitleUpdate(BaseModel):
    title: str


class DashboardFiltersUpdate(BaseModel):
    global_filters: str  # JSON string
