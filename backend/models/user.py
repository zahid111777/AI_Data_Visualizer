from sqlalchemy import Column, Integer, String, Boolean, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(String, default="user")  # user | admin
    datasets_count = Column(Integer, default=0)
    preferred_provider = Column(String, default="auto")  # auto|groq|openrouter|openai|gemini
    encrypted_groq_key = Column(String, nullable=True)
    encrypted_openrouter_key = Column(String, nullable=True)
    encrypted_openai_key = Column(String, nullable=True)
    encrypted_gemini_key = Column(String, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    datasets = relationship("Dataset", back_populates="user")
    dashboards = relationship("Dashboard", back_populates="user")
    chat_messages = relationship("ChatMessage", back_populates="user")
