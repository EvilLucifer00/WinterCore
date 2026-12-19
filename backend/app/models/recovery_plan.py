"""Recovery plan SQLAlchemy ORM model."""

from app.db.base import Base, SQLALCHEMY_AVAILABLE

if SQLALCHEMY_AVAILABLE:
    from datetime import datetime, timezone

    from sqlalchemy import Boolean, DateTime, Float, ForeignKey, String
    from sqlalchemy.dialects.postgresql import JSONB
    from sqlalchemy.orm import Mapped, mapped_column, relationship
    from sqlalchemy.types import JSON

    JSONType = JSON().with_variant(JSONB(), "postgresql")

    class RecoveryPlanModel(Base):
        __tablename__ = "recovery_plans"

        id: Mapped[str] = mapped_column(String(64), primary_key=True)
        simulation_id: Mapped[str] = mapped_column(
            String(64), ForeignKey("simulations.id", ondelete="CASCADE"), nullable=False, index=True
        )
        recommended_plan_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
        is_feasible: Mapped[bool] = mapped_column(Boolean, default=True)
        estimated_cost_inr: Mapped[float] = mapped_column(Float, default=0.0)
        impact_score_after: Mapped[float] = mapped_column(Float, default=0.0)
        payload: Mapped[dict] = mapped_column(JSONType, default=dict)
        created_at: Mapped[datetime] = mapped_column(
            DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
        )

        simulation = relationship("SimulationModel", back_populates="recovery_plans")
