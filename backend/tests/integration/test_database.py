from app.db.base import Base, SQLALCHEMY_AVAILABLE


def test_database_metadata_registered():
    if not SQLALCHEMY_AVAILABLE:
        return
    from app import models  # noqa: F401

    expected_tables = {
        "events",
        "arrangements",
        "dependencies",
        "resources",
        "simulations",
        "recovery_plans",
        "simulation_logs",
    }
    assert expected_tables.issubset(set(Base.metadata.tables.keys()))
