from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class ChartConfigCreate(BaseModel):
    dashboard_id: int
    chart_type: str
    title: str
    x_column: Optional[str] = None
    y_column: Optional[str] = None
    group_by_column: Optional[str] = None
    aggregation: str = "sum"
    filters: Optional[str] = None
    color_scheme: Optional[str] = None
    sort_order: Optional[str] = None
    limit: Optional[int] = None
    position_x: int = 0
    position_y: int = 0
    width: int = 6
    height: int = 4


class ChartConfigUpdate(BaseModel):
    chart_type: Optional[str] = None
    title: Optional[str] = None
    x_column: Optional[str] = None
    y_column: Optional[str] = None
    group_by_column: Optional[str] = None
    aggregation: Optional[str] = None
    filters: Optional[str] = None
    color_scheme: Optional[str] = None
    sort_order: Optional[str] = None
    limit: Optional[int] = None
    position_x: Optional[int] = None
    position_y: Optional[int] = None
    width: Optional[int] = None
    height: Optional[int] = None


class ChartConfigResponse(BaseModel):
    id: int
    dashboard_id: int
    chart_type: str
    title: str
    x_column: Optional[str] = None
    y_column: Optional[str] = None
    group_by_column: Optional[str] = None
    aggregation: str
    filters: Optional[str] = None
    color_scheme: Optional[str] = None
    sort_order: Optional[str] = None
    limit: Optional[int] = None
    position_x: int
    position_y: int
    width: int
    height: int
    ai_reasoning: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class ChartDataRequest(BaseModel):
    dataset_id: int
    chart_type: str
    x_column: Optional[str] = None
    y_column: Optional[str] = None
    group_by_column: Optional[str] = None
    aggregation: str = "sum"
    filters: Optional[str] = None
    sort_order: Optional[str] = None
    limit: Optional[int] = None
