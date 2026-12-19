"""In-process metrics with optional Prometheus exporter."""

from __future__ import annotations

from collections import Counter

_REQUEST_COUNTER: Counter[tuple[str, int]] = Counter()
_SIMULATION_COUNTER: int = 0

try:
    from prometheus_client import Counter as PromCounter

    _PROM_REQUESTS = PromCounter(
        "seasonforge_http_requests_total",
        "Total HTTP requests handled by SeasonForge API",
        ["method", "path", "status"],
    )
    _PROM_SIMULATIONS = PromCounter(
        "seasonforge_simulations_total",
        "Total failure simulations executed",
    )
except ImportError:  # pragma: no cover
    _PROM_REQUESTS = None
    _PROM_SIMULATIONS = None


def record_request(method: str, path: str, status_code: int, duration_ms: float) -> None:
    _REQUEST_COUNTER[(method, status_code)] += 1
    if _PROM_REQUESTS is not None:
        _PROM_REQUESTS.labels(method=method, path=path, status=str(status_code)).inc()


def record_simulation() -> None:
    global _SIMULATION_COUNTER
    _SIMULATION_COUNTER += 1
    if _PROM_SIMULATIONS is not None:
        _PROM_SIMULATIONS.inc()


def get_metrics_snapshot() -> dict[str, object]:
    return {
        "simulations_executed": _SIMULATION_COUNTER,
        "requests_total": sum(_REQUEST_COUNTER.values()),
        "requests_by_status": {f"{m}:{s}": c for (m, s), c in _REQUEST_COUNTER.items()},
    }
