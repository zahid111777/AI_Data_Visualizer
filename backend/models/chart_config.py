from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from database import Base


class ChartConfig(Base):
    __tablename__ = "chart_configs"

    id = Column(Integer, primary_key=True, index=True)
    dashboard_id = Column(Integer, ForeignKey("dashboards.id"), nullable=False)
    chart_type = Column(String, nullable=False)  # line|bar|pie|scatter|histogram|heatmap|area|donut|stacked_bar
    title = Column(String, nullable=False)
    x_column = Column(String, nullable=True)
    y_column = Column(String, nullable=True)
    group_by_column = Column(String, nullable=True)
    aggregation = Column(String, default="sum")  # sum|avg|count|min|max
    filters = Column(Text, nullable=True)  # JSON string
    color_scheme = Column(Text, nullable=True)  # JSON string: array of hex colors
    sort_order = Column(String, nullable=True)  # asc|desc
    limit = Column(Integer, nullable=True)
    position_x = Column(Integer, default=0)
    position_y = Column(Integer, default=0)
    width = Column(Integer, default=6)
    height = Column(Integer, default=4)
    ai_reasoning = Column(Text, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    dashboard = relationship("Dashboard", back_populates="charts")
