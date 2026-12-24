class ServiceError(Exception):
    code = "internal_error"
    http_status = 500


class BackendUnavailable(ServiceError):
    code = "backend_unavailable"
    http_status = 503


class BackendContractError(ServiceError):
    code = "backend_contract_error"
    http_status = 502


class SimulationNotFound(ServiceError):
    code = "simulation_not_found"
    http_status = 404


class SnapshotMismatch(ServiceError):
    code = "snapshot_mismatch"
    http_status = 409


class ExecutionLimitExceeded(ServiceError):
    code = "execution_limit_exceeded"


class ModelUnavailable(ServiceError):
    code = "model_unavailable"
    http_status = 503


class InvalidModelOutput(ServiceError):
    code = "invalid_model_output"
    http_status = 502
