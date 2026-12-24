import logging
import re
import sys
from contextlib import asynccontextmanager
from uuid import uuid4

import httpx
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.backend import HTTPBackend, MockBackend
from app.config import Settings
from app.errors import ServiceError
from app.planners import MockPlanner, StrandsPlanner
from app.response import build_response
from app.schemas import RecoveryRequest, RecoveryResponse
from app.workflow import Run, logger, run_recovery


def create_app(
    settings: Settings | None = None,
    *,
    backend_factory=None,
    planner_factory=None,
) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        config = app.state.settings = settings or Settings()
        logger.setLevel(config.log_level.upper())
        if not logger.hasHandlers():
            logger.addHandler(logging.StreamHandler(sys.stdout))
        async with httpx.AsyncClient(
            base_url=str(config.backend_base_url),
            timeout=config.backend_timeout_seconds,
            follow_redirects=False,
            trust_env=False,
        ) as client:
            app.state.backend_client = client
            yield

    app = FastAPI(title="SeasonForge Agent", lifespan=lifespan)

    @app.exception_handler(RequestValidationError)
    async def validation_error(_request: Request, error: RequestValidationError):
        details = []
        for issue in error.errors():
            kind = issue["type"]
            path = issue["loc"]
            location = ["body"]
            if path and path[0] == "body" and len(path) > 1 and path[1] in RecoveryRequest.model_fields:
                location.append(path[1])
            message = {"missing": "Field required.", "extra_forbidden": "Unexpected field.",
                       "json_invalid": "Invalid JSON body."}.get(kind, "Invalid value.")
            details.append({"loc": location, "msg": message, "type": kind})
        return JSONResponse(status_code=422, content={"detail": details})

    @app.get("/api/v1/health")
    async def health():
        config = app.state.settings
        return {
            "service": "seasonforge-agent",
            "status": "ok",
            "use_mock_backend": config.use_mock_backend,
            "use_mock_model": config.use_mock_model,
        }

    def error_response(error: ServiceError, run: Run):
        return JSONResponse(
            status_code=error.http_status,
            content={"error": {"code": error.code, "execution_id": run.execution_id}},
            headers={"X-Request-ID": run.request_id},
        )

    @app.post("/api/v1/recovery", response_model=RecoveryResponse)
    async def recovery(payload: RecoveryRequest, request: Request):
        config = request.app.state.settings
        incoming_id = request.headers.get("X-Request-ID", "")
        request_id = (
            incoming_id if re.fullmatch(r"[\w.-]{1,100}", incoming_id, re.ASCII) else uuid4().hex
        )
        run = Run(payload, config, request_id=request_id)
        try:
            if backend_factory:
                backend = backend_factory(run)
            elif config.use_mock_backend:
                backend = MockBackend(payload.simulation_id)
            else:
                backend = HTTPBackend(
                    request.app.state.backend_client,
                    run.execution_id,
                    run.request_id,
                    config.backend_timeout_seconds,
                )
            planner = (
                planner_factory(run)
                if planner_factory
                else (MockPlanner() if config.use_mock_model else StrandsPlanner())
            )
            explain = planner.explain if isinstance(planner, StrandsPlanner) else None
            await run_recovery(run, backend, planner, explain=explain)
            if run.error and run.best is None:
                return error_response(run.error, run)
            response = build_response(run)
            return JSONResponse(
                content=response.model_dump(mode="json"),
                headers={"X-Request-ID": run.request_id},
            )
        except Exception:  # noqa: BLE001 - API boundary returns a stable error envelope.
            run.log({"operation": "recovery_api", "status": "error"})
            return error_response(ServiceError(), run)

    return app


app = create_app()
