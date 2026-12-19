"""Simulation log SQLAlchemy ORM model."""

from app.db.base import Base, SQLALCHEMY_AVAILABLE

if SQLALCHEMY_AVAILABLE:
    from sqlalchemy import ForeignKey, Integer, String, Text
    from sqlalchemy.dialects.postgresql import JSONB
    from sqlalchemy.orm import Mapped, mapped_column, relationship
    from sqlalchemy.types import JSON

    JSONType = JSON().with_variant(JSONB(), "postgresql")

    class SimulationLogModel(Base):
        __tablename__ = "simulation_logs"

        id: Mapped[str] = mapped_column(String(64), primary_key=True)
        simulation_id: Mapped[str] = mapped_column(
            String(64), ForeignKey("simulations.id", ondelete="CASCADE"), nullable=False, index=True
        )
        sequence: Mapped[int] = mapped_column(Integer, nullable=False)
        timestamp: Mapped[str] = mapped_column(String(32), default="19:00:00")
        phase: Mapped[str] = mapped_column(String(32), default="propagation")
        node_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
        status: Mapped[str | None] = mapped_column(String(32), nullable=True)
        edge_ids: Mapped[list] = mapped_column(JSONType, default=list)
        message: Mapped[str] = mapped_column(Text, default="")

        simulation = relationship("SimulationModel", back_populates="logs")
