"""Resource and backup resource schemas."""

from typing import Optional

from pydantic import Field

from app.schemas.common import APIBaseModel


class Resource(APIBaseModel):
    """Primary or backup resource available for an event and recovery optimization."""

    id: str = Field(..., min_length=1)
    name: Optional[str] = None
    type: str = "backup"
    primary_resource_id: Optional[str] = None
    backup_for: Optional[str] = None
    available_quantity: float = Field(default=1, ge=0)
    capacity: Optional[float] = Field(default=None, ge=0)
    backup_capacity: Optional[float] = Field(default=None, ge=0)
    activation_cost_inr: float = Field(default=0, ge=0)
    activation_time_minutes: float = Field(default=30, ge=0)
    available: bool = True
    availability_status: str = "standby"

    @property
    def effective_capacity(self) -> float:
        if self.backup_capacity is not None:
            return float(self.backup_capacity)
        if self.capacity is not None:
            return float(self.capacity)
        return 0.0

    @property
    def target_node_id(self) -> Optional[str]:
        return self.backup_for or self.primary_resource_id

    @property
    def display_name(self) -> str:
        return self.name or self.id

    @property
    def is_available(self) -> bool:
        return self.available and self.availability_status != "unavailable" and self.available_quantity > 0


class BackupResource(Resource):
    """Alias schema representing a standby/confirmed backup resource."""

    pass
