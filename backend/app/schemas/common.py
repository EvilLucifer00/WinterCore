"""Common response envelopes and shared metadata models."""

from typing import Any, Optional

from pydantic import BaseModel, ConfigDict


class APIBaseModel(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="ignore", populate_by_name=True)


class APIRequestModel(BaseModel):
    """Strict base model rejecting unexpected fields on incoming API requests."""

    model_config = ConfigDict(from_attributes=True, extra="forbid", populate_by_name=True)


class MessageResponse(BaseModel):
    message: str
    detail: Optional[Any] = None


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str
    storage_backend: str
    environment: str


class ReadinessResponse(BaseModel):
    ready: bool
    checks: dict[str, str]
