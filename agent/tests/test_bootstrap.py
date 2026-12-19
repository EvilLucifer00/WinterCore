import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


def test_mock_health():
    with TestClient(create_app(Settings(_env_file=None))) as client:
        assert client.get("/api/v1/health").json() == {
            "service": "seasonforge-agent",
            "status": "ok",
            "use_mock_backend": True,
            "use_mock_model": True,
        }


@pytest.mark.parametrize(
    "overrides",
    [
        {"app_env": "production"},
        {"max_tool_calls": 0},
        {"use_mock_model": False, "aws_region": "", "bedrock_model_id": ""},
    ],
)
def test_configuration_rejected(overrides):
    with pytest.raises(ValueError):
        Settings(_env_file=None, **overrides)
