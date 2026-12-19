"""Simulation SQLAlchemy ORM model."""

from app.db.base import Base, SQLALCHEMY_AVAILABLE

if SQLALCHEMY_AVAILABLE:
    from datetime import datetime, timezone

    from sqlalchemy import DateTime, Float, ForeignKey, Integer, String
    from sqlalchemy.dialects.postgresql import JSONB
    from sqlalchemy.orm import Mapped, mapped_column, relationship
    from sqlalchemy.types import JSON

    JSONType = JSON().with_variant(JSONB(), "postgresql")

    class SimulationModel(Base):
        __tablename__ = "simulations"

        id: Mapped[str] = mapped_column(String(64), primary_key=True)
        event_id: Mapped[str] = mapped_column(
            String(64), ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True
        )
        status: Mapped[str] = mapped_column(String(32), default="completed")
        scenario_type: Mapped[str] = mapped_column(String(64), nullable=False)
        root_cause: Mapped[str] = mapped_column(String(128), nullable=False)
        impact_score: Mapped[float] = mapped_column(Float, default=0.0)
        severity_label: Mapped[str] = mapped_column(String(32), default="Low")
        affected_attendees: Mapped[int] = mapped_column(Integer, default=0)
        schedule_delay_minutes: Mapped[int] = mapped_column(Integer, default=0)
        snapshot_id: Mapped[str] = mapped_column(String(64), nullable=False)
        result_payload: Mapped[dict] = mapped_column(JSONType, default=dict)
        snapshot_payload: Mapped[dict] = mapped_column(JSONType, default=dict)
        created_at: Mapped[datetime] = mapped_column(
            DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
        )

        event = relationship("EventModel", back_populates="simulations")
        recovery_plans = relationship("RecoveryPlanModel", back_populates="simulation", cascade="all, delete-orphan")
        logs = relationship("SimulationLogModel", back_populates="simulation", cascade="all, delete-orphan")
