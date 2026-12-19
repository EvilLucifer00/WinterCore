"""SQLAlchemy ORM models for PostgreSQL persistence."""

from app.db.base import SQLALCHEMY_AVAILABLE

if SQLALCHEMY_AVAILABLE:
    from app.models.arrangement import ArrangementModel
    from app.models.dependency import DependencyModel
    from app.models.event import EventModel
    from app.models.recovery_plan import RecoveryPlanModel
    from app.models.resource import ResourceModel
    from app.models.simulation import SimulationModel
    from app.models.simulation_log import SimulationLogModel

    __all__ = [
        "EventModel",
        "ArrangementModel",
        "DependencyModel",
        "ResourceModel",
        "SimulationModel",
        "RecoveryPlanModel",
        "SimulationLogModel",
    ]
