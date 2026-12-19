"""Arrangement SQLAlchemy ORM model."""

from app.db.base import Base, SQLALCHEMY_AVAILABLE

if SQLALCHEMY_AVAILABLE:
    from sqlalchemy import Boolean, ForeignKey, String
    from sqlalchemy.dialects.postgresql import JSONB
    from sqlalchemy.orm import Mapped, mapped_column, relationship
    from sqlalchemy.types import JSON

    JSONType = JSON().with_variant(JSONB(), "postgresql")

    class ArrangementModel(Base):
        __tablename__ = "arrangements"

        id: Mapped[str] = mapped_column(String(64), primary_key=True)
        event_id: Mapped[str] = mapped_column(
            String(64), ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True
        )
        node_key: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
        name: Mapped[str] = mapped_column(String(255), nullable=False)
        category: Mapped[str] = mapped_column(String(64), default="arrangement")
        type: Mapped[str] = mapped_column(String(64), default="arrangement")
        priority: Mapped[str] = mapped_column(String(32), default="medium")
        available: Mapped[bool] = mapped_column(Boolean, default=True)
        attributes: Mapped[dict] = mapped_column(JSONType, default=dict)

        event = relationship("EventModel", back_populates="arrangements")
