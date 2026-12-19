"""Event SQLAlchemy ORM model."""

from app.db.base import Base, SQLALCHEMY_AVAILABLE

if SQLALCHEMY_AVAILABLE:
    from datetime import datetime, timezone

    from sqlalchemy import DateTime, Float, Integer, String, Text
    from sqlalchemy.dialects.postgresql import JSONB
    from sqlalchemy.orm import Mapped, mapped_column, relationship
    from sqlalchemy.types import JSON

    JSONType = JSON().with_variant(JSONB(), "postgresql")

    class EventModel(Base):
        __tablename__ = "events"

        id: Mapped[str] = mapped_column(String(64), primary_key=True)
        name: Mapped[str] = mapped_column(String(255), nullable=False)
        occasion: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
        location: Mapped[str] = mapped_column(String(255), default="Unspecified Location")
        start_datetime: Mapped[str | None] = mapped_column(String(64), nullable=True)
        duration_minutes: Mapped[float] = mapped_column(Float, default=240.0)
        expected_attendees: Mapped[int] = mapped_column(Integer, nullable=False)
        venue_type: Mapped[str] = mapped_column(String(32), default="outdoor")
        budget_inr: Mapped[float] = mapped_column(Float, default=0.0)
        emergency_budget_inr: Mapped[float] = mapped_column(Float, default=0.0)
        available_volunteers: Mapped[int] = mapped_column(Integer, default=0)
        time_until_event_minutes: Mapped[float] = mapped_column(Float, default=180.0)
        description: Mapped[str] = mapped_column(Text, default="")
        status: Mapped[str] = mapped_column(String(32), default="draft")
        extra_metadata: Mapped[dict] = mapped_column(JSONType, default=dict)
        created_at: Mapped[datetime] = mapped_column(
            DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
        )

        arrangements = relationship("ArrangementModel", back_populates="event", cascade="all, delete-orphan")
        dependencies = relationship("DependencyModel", back_populates="event", cascade="all, delete-orphan")
        resources = relationship("ResourceModel", back_populates="event", cascade="all, delete-orphan")
        simulations = relationship("SimulationModel", back_populates="event", cascade="all, delete-orphan")
