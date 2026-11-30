from sqlalchemy import Column, Integer, String, ForeignKey, DateTime
from sqlalchemy.sql import func
from app.db.database import Base
from app.models.product import _JSONB


class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, ForeignKey("sessions.session_id"), nullable=False)
    role = Column(String, nullable=False)
    content = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    langsmith_run_id = Column(String, nullable=True)
    # What the reply showed besides its text: product cards, filter chips, order cards (Phase 6). Reopening
    # a chat redraws them from here, so the screen matches what the conversation's state says was shown.
    parts = Column(_JSONB, nullable=True)
