from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from database import Base


class Dashboard(Base):
    __tablename__ = "dashboards"

    id = Column(Integer, primary_key=True, index=True)
    dataset_id = Column(Integer, ForeignKey("datasets.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    title = Column(String, default="Untitled Dashboard")
    layout_config = Column(Text, nullable=True)  # JSON string: react-grid-layout positions
    stat_cards_config = Column(Text, nullable=True)  # JSON string: key metrics
    global_filters = Column(Text, nullable=True)  # JSON string: active filters
    ai_narrative = Column(Text, nullable=True)
    is_public = Column(Boolean, default=False)
    share_token = Column(String, nullable=True, unique=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    dataset = relationship("Dataset", back_populates="dashboard")
    user = relationship("User", back_populates="dashboards")
    charts = relationship("ChartConfig", back_populates="dashboard", cascade="all, delete-orphan")
