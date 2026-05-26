from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from database import Base


class Dataset(Base):
    __tablename__ = "datasets"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    original_filename = Column(String, nullable=False)
    file_type = Column(String, nullable=False)  # csv | xlsx | json
    row_count = Column(Integer, default=0)
    column_count = Column(Integer, default=0)
    columns_metadata = Column(Text, nullable=True)  # JSON string
    data_profile = Column(Text, nullable=True)  # JSON string: AI profiling summary
    file_path = Column(String, nullable=False)
    file_size_bytes = Column(Integer, default=0)
    is_cleaned = Column(Boolean, default=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    user = relationship("User", back_populates="datasets")
    dashboard = relationship("Dashboard", back_populates="dataset", uselist=False)
    chat_messages = relationship("ChatMessage", back_populates="dataset")
