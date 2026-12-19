"""Canonical enumerations shared across engine, schemas, and API layers."""

from enum import Enum


class NodeStatus(str, Enum):
    HEALTHY = "healthy"
    WARNING = "warning"
    DEGRADED = "degraded"
    FAILED = "failed"
    BLOCKED = "blocked"
    RECOVERING = "recovering"
    INACTIVE = "inactive"


class Priority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class DependencyCondition(str, Enum):
    ALL = "ALL"
    ANY = "ANY"
    CAPACITY = "CAPACITY"
    OPTIONAL = "OPTIONAL"
    TIME = "TIME"


class DependencyType(str, Enum):
    ALL_REQUIRED = "all_required"
    ANY_ALTERNATIVE = "any_alternative"
    MINIMUM_CAPACITY = "minimum_capacity"
    OPTIONAL = "optional"
    AVAILABILITY = "availability"
    CAPACITY = "capacity"
    TIME = "time"
    POWER = "power"
    INVENTORY = "inventory"
    STAFFING = "staffing"


DEPENDENCY_TYPE_TO_CONDITION: dict[str, DependencyCondition] = {
    "all_required": DependencyCondition.ALL,
    "availability": DependencyCondition.ALL,
    "power": DependencyCondition.ALL,
    "inventory": DependencyCondition.ALL,
    "staffing": DependencyCondition.ALL,
    "ALL": DependencyCondition.ALL,
    "any_alternative": DependencyCondition.ANY,
    "ANY": DependencyCondition.ANY,
    "minimum_capacity": DependencyCondition.CAPACITY,
    "capacity": DependencyCondition.CAPACITY,
    "CAPACITY": DependencyCondition.CAPACITY,
    "optional": DependencyCondition.OPTIONAL,
    "OPTIONAL": DependencyCondition.OPTIONAL,
    "time": DependencyCondition.TIME,
    "TIME": DependencyCondition.TIME,
}

VALID_DEPENDENCY_TYPES: set[str] = set(DEPENDENCY_TYPE_TO_CONDITION.keys())


class RecoveryActionType(str, Enum):
    ACTIVATE_BACKUP = "ACTIVATE_BACKUP"
    REALLOCATE_RESOURCE = "REALLOCATE_RESOURCE"
    SWITCH_VENDOR = "SWITCH_VENDOR"
    CHANGE_VENUE = "CHANGE_VENUE"
    RESCHEDULE_ACTIVITY = "RESCHEDULE_ACTIVITY"
    TRANSFER_INVENTORY = "TRANSFER_INVENTORY"
    REDUCE_DEMAND = "REDUCE_DEMAND"


ACTION_TYPE_ALIASES: dict[str, RecoveryActionType] = {
    "ACTIVATE_BACKUP": RecoveryActionType.ACTIVATE_BACKUP,
    "activate_backup": RecoveryActionType.ACTIVATE_BACKUP,
    "activate_backup_venue": RecoveryActionType.CHANGE_VENUE,
    "CHANGE_VENUE": RecoveryActionType.CHANGE_VENUE,
    "change_venue": RecoveryActionType.CHANGE_VENUE,
    "relocate_venue": RecoveryActionType.CHANGE_VENUE,
    "lease_auxiliary_dome": RecoveryActionType.CHANGE_VENUE,
    "REALLOCATE_RESOURCE": RecoveryActionType.REALLOCATE_RESOURCE,
    "reallocate_resource": RecoveryActionType.REALLOCATE_RESOURCE,
    "reroute_stage_rigging": RecoveryActionType.REALLOCATE_RESOURCE,
    "consolidate_catering": RecoveryActionType.REALLOCATE_RESOURCE,
    "SWITCH_VENDOR": RecoveryActionType.SWITCH_VENDOR,
    "switch_vendor": RecoveryActionType.SWITCH_VENDOR,
    "RESCHEDULE_ACTIVITY": RecoveryActionType.RESCHEDULE_ACTIVITY,
    "reschedule_activity": RecoveryActionType.RESCHEDULE_ACTIVITY,
    "split_schedule_sessions": RecoveryActionType.RESCHEDULE_ACTIVITY,
    "TRANSFER_INVENTORY": RecoveryActionType.TRANSFER_INVENTORY,
    "transfer_inventory": RecoveryActionType.TRANSFER_INVENTORY,
    "REDUCE_DEMAND": RecoveryActionType.REDUCE_DEMAND,
    "reduce_demand": RecoveryActionType.REDUCE_DEMAND,
}


class SimulationStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class ScenarioType(str, Enum):
    VENUE_UNAVAILABLE = "venue_unavailable"
    POWER_FAILURE = "power_failure"
    VENDOR_CANCELLATION = "vendor_cancellation"
    WINTER_RAINFALL = "winter_rainfall"
    DENSE_FOG = "dense_fog"
    COLD_WAVE = "cold_wave"
    VISITOR_SURGE = "visitor_surge"
    MERCHANDISE_SHORTAGE = "merchandise_shortage"
    TRANSPORTATION_DELAY = "transportation_delay"
    VOLUNTEER_SHORTAGE = "volunteer_shortage"
    CUSTOM = "custom"


class ViolationType(str, Enum):
    BUDGET_EXCEEDED = "BUDGET_EXCEEDED"
    INSUFFICIENT_CAPACITY = "INSUFFICIENT_CAPACITY"
    TIME_EXCEEDED = "TIME_EXCEEDED"
    RESOURCE_UNAVAILABLE = "RESOURCE_UNAVAILABLE"
    DOUBLE_ALLOCATION = "DOUBLE_ALLOCATION"
    DEPENDENCY_UNSATISFIED = "DEPENDENCY_UNSATISFIED"
    INVALID_ACTION = "INVALID_ACTION"


class SeverityLabel(str, Enum):
    LOW = "Low"
    MODERATE = "Moderate"
    HIGH = "High"
    CRITICAL = "Critical"
