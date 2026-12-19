"""HTTP client for invoking Member 1's external AI recovery agent service."""

from __future__ import annotations

import logging
from typing import Any, Optional

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class AgentClient:
    """Async client calling the external AI agent when AGENT_ENABLED=true."""

    def __init__(
        self,
        base_url: Optional[str] = None,
        timeout_seconds: Optional[float] = None,
        enabled: Optional[bool] = None,
    ) -> None:
        settings = get_settings()
        self.base_url = (base_url or settings.agent_base_url).rstrip("/")
        self.timeout_seconds = timeout_seconds or settings.agent_timeout_seconds
        self.enabled = settings.agent_enabled if enabled is None else enabled

    async def request_recovery_plan(self, simulation_payload: dict[str, Any]) -> Optional[dict[str, Any]]:
        """POST simulation context to the AI agent; returns None if disabled or unavailable."""
        if not self.enabled:
            return None
        try:
            import httpx
        except ImportError:
            logger.warning("httpx not installed; falling back to built-in recovery planner.")
            return None

        url = f"{self.base_url}/recover"
        try:
            async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                response = await client.post(url, json=simulation_payload)
                response.raise_for_status()
                return response.json()
        except Exception as exc:
            logger.warning("External AI agent call to %s failed: %s", url, exc)
            return None
