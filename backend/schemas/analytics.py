from pydantic import BaseModel
from typing import Optional, List, Any


class StatCardConfig(BaseModel):
    title: str
    value: Any
    description: Optional[str] = None
    change: Optional[float] = None


class ChartRecommendation(BaseModel):
    chart_type: str
    title: str
    x_column: Optional[str] = None
    y_column: Optional[str] = None
    group_by_column: Optional[str] = None
    aggregation: str = "count"
    reasoning: str = ""
    insight_question: str = ""


class AnalysisResponse(BaseModel):
    stat_cards: List[StatCardConfig]
    chart_recommendations: List[ChartRecommendation]
    narrative: str
