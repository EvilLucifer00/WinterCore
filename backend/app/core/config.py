"""Environment-driven application configuration."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import List

from dotenv import load_dotenv
from pydantic import BaseModel, Field

load_dotenv()

try:
    from pydantic_settings import BaseSettings, SettingsConfigDict

    class Settings(BaseSettings):
        """Application settings loaded from environment variables."""

        model_config = SettingsConfigDict(
            env_file=".env",
            env_file_encoding="utf-8",
            extra="ignore",
        )

        app_name: str = "SeasonForge / WinterCore API"
        app_version: str = "1.0.0"
        environment: str = "production"
        debug: bool = False
        api_v1_prefix: str = "/api/v1"

        host: str = "0.0.0.0"
        port: int = 8000

        # Storage: "memory" (default for fast zero-setup dev) or "postgres"
        storage_backend: str = "memory"
        database_url: str = ""
        sync_database_url: str = ""
        redis_url: str = ""

        # Demo seeding & telemetry flags (disabled in production by default)
        seed_demo_data: bool = False
        enable_metrics_endpoint: bool = False

        # Rate limiting (requests per 60s window)
        rate_limit_enabled: bool = True
        rate_limit_default_per_minute: int = 120
        rate_limit_compute_per_minute: int = 20
        trusted_proxy_ips: str = ""

        # External integrations
        agent_base_url: str = ""
        agent_timeout_seconds: float = 30.0
        agent_enabled: bool = False

        # Data templates path (auto-falls back to bundled defaults)
        data_dir: str = str(Path(__file__).resolve().parents[3] / "data")
        frontend_mocks_dir: str = str(
            Path(__file__).resolve().parents[3] / "frontend" / "src" / "mocks"
        )

        # CORS (explicit origins only — never "*")
        cors_origins: str = ""

        # Simulation limits
        max_graph_nodes: int = 500
        max_graph_edges: int = 2000
        max_batch_scenarios: int = 50
        default_time_until_event_minutes: int = 120

        # Logging
        log_level: str = "INFO"

        @property
        def is_production(self) -> bool:
            return self.environment.strip().lower() == "production"

        @property
        def should_seed_demo_data(self) -> bool:
            return self.seed_demo_data or not self.is_production

        @property
        def cors_origin_list(self) -> List[str]:
            origins = [o.strip() for o in self.cors_origins.split(",") if o.strip() and o.strip() != "*"]
            if origins:
                return origins
            if not self.is_production:
                return ["http://localhost:3000", "http://127.0.0.1:3000"]
            return []

        @property
        def trusted_proxy_ip_list(self) -> set[str]:
            return {ip.strip() for ip in self.trusted_proxy_ips.split(",") if ip.strip()}

        def validate_runtime(self) -> None:
            if self.storage_backend == "postgres" and not self.database_url:
                raise RuntimeError(
                    "DATABASE_URL must be set via environment variable when STORAGE_BACKEND=postgres."
                )
            if self.agent_enabled and not self.agent_base_url:
                raise RuntimeError(
                    "AGENT_BASE_URL must be set via environment variable when AGENT_ENABLED=true."
                )

except ImportError:

    class Settings(BaseModel):  # type: ignore[no-redef]
        """Fallback settings model when pydantic-settings is not installed."""

        app_name: str = Field(default_factory=lambda: os.getenv("APP_NAME", "SeasonForge / WinterCore API"))
        app_version: str = Field(default_factory=lambda: os.getenv("APP_VERSION", "1.0.0"))
        environment: str = Field(default_factory=lambda: os.getenv("ENVIRONMENT", "production"))
        debug: bool = Field(default_factory=lambda: os.getenv("DEBUG", "false").lower() == "true")
        api_v1_prefix: str = Field(default_factory=lambda: os.getenv("API_V1_PREFIX", "/api/v1"))

        host: str = Field(default_factory=lambda: os.getenv("HOST", "0.0.0.0"))
        port: int = Field(default_factory=lambda: int(os.getenv("PORT", "8000")))

        storage_backend: str = Field(default_factory=lambda: os.getenv("STORAGE_BACKEND", "memory"))
        database_url: str = Field(default_factory=lambda: os.getenv("DATABASE_URL", ""))
        sync_database_url: str = Field(default_factory=lambda: os.getenv("SYNC_DATABASE_URL", ""))
        redis_url: str = Field(default_factory=lambda: os.getenv("REDIS_URL", ""))

        seed_demo_data: bool = Field(
            default_factory=lambda: os.getenv("SEED_DEMO_DATA", "false").lower() == "true"
        )
        enable_metrics_endpoint: bool = Field(
            default_factory=lambda: os.getenv("ENABLE_METRICS_ENDPOINT", "false").lower() == "true"
        )

        rate_limit_enabled: bool = Field(
            default_factory=lambda: os.getenv("RATE_LIMIT_ENABLED", "true").lower() == "true"
        )
        rate_limit_default_per_minute: int = Field(
            default_factory=lambda: int(os.getenv("RATE_LIMIT_DEFAULT_PER_MINUTE", "120"))
        )
        rate_limit_compute_per_minute: int = Field(
            default_factory=lambda: int(os.getenv("RATE_LIMIT_COMPUTE_PER_MINUTE", "20"))
        )
        trusted_proxy_ips: str = Field(default_factory=lambda: os.getenv("TRUSTED_PROXY_IPS", ""))

        agent_base_url: str = Field(default_factory=lambda: os.getenv("AGENT_BASE_URL", ""))
        agent_timeout_seconds: float = Field(
            default_factory=lambda: float(os.getenv("AGENT_TIMEOUT_SECONDS", "30.0"))
        )
        agent_enabled: bool = Field(default_factory=lambda: os.getenv("AGENT_ENABLED", "false").lower() == "true")

        data_dir: str = Field(
            default_factory=lambda: os.getenv(
                "DATA_DIR", str(Path(__file__).resolve().parents[3] / "data")
            )
        )
        frontend_mocks_dir: str = Field(
            default_factory=lambda: os.getenv(
                "FRONTEND_MOCKS_DIR",
                str(Path(__file__).resolve().parents[3] / "frontend" / "src" / "mocks"),
            )
        )

        cors_origins: str = Field(default_factory=lambda: os.getenv("CORS_ORIGINS", ""))

        max_graph_nodes: int = Field(default_factory=lambda: int(os.getenv("MAX_GRAPH_NODES", "500")))
        max_graph_edges: int = Field(default_factory=lambda: int(os.getenv("MAX_GRAPH_EDGES", "2000")))
        max_batch_scenarios: int = Field(default_factory=lambda: int(os.getenv("MAX_BATCH_SCENARIOS", "50")))
        default_time_until_event_minutes: int = Field(
            default_factory=lambda: int(os.getenv("DEFAULT_TIME_UNTIL_EVENT_MINUTES", "120"))
        )

        log_level: str = Field(default_factory=lambda: os.getenv("LOG_LEVEL", "INFO"))

        @property
        def is_production(self) -> bool:
            return self.environment.strip().lower() == "production"

        @property
        def should_seed_demo_data(self) -> bool:
            return self.seed_demo_data or not self.is_production

        @property
        def cors_origin_list(self) -> List[str]:
            origins = [o.strip() for o in self.cors_origins.split(",") if o.strip() and o.strip() != "*"]
            if origins:
                return origins
            if not self.is_production:
                return ["http://localhost:3000", "http://127.0.0.1:3000"]
            return []

        @property
        def trusted_proxy_ip_list(self) -> set[str]:
            return {ip.strip() for ip in self.trusted_proxy_ips.split(",") if ip.strip()}

        def validate_runtime(self) -> None:
            if self.storage_backend == "postgres" and not self.database_url:
                raise RuntimeError(
                    "DATABASE_URL must be set via environment variable when STORAGE_BACKEND=postgres."
                )
            if self.agent_enabled and not self.agent_base_url:
                raise RuntimeError(
                    "AGENT_BASE_URL must be set via environment variable when AGENT_ENABLED=true."
                )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached singleton Settings instance."""
    return Settings()
