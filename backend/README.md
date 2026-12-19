# SeasonForge / WinterCore — Backend (Member 2)

Modular monolith backend providing the standalone simulation engine, dependency graph builder/validator, failure propagation, operational rule evaluation, normalized impact scoring, constraint validation, resource optimization, REST APIs, and PostgreSQL ORM models.

## Quick start (zero-setup in-memory mode)

```bash
cd backend
source winterCore_venv/bin/activate
uvicorn app.main:app --reload --port 8000
```

Interactive OpenAPI docs: `http://localhost:8000/docs`

To point the existing frontend at this backend, run the frontend with `NEXT_PUBLIC_USE_MOCKS=false` and `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000/api/v1`.

## Full dependency installation (PostgreSQL + NetworkX + OR-Tools + pytest)

```bash
pip install -r requirements-dev.txt
```

Set `STORAGE_BACKEND=postgres` and `DATABASE_URL` in `.env` (see `.env.example`) and run Alembic migrations:

```bash
alembic revision --autogenerate -m "initial schema"
alembic upgrade head
```

## Architecture

- `app/engine/` — Pure, standalone computational engine (zero FastAPI / DB dependencies):
  - `graph/`: `MultiDiGraph` builder, validator, JSON serializer, `ALL`/`ANY`/`CAPACITY`/`OPTIONAL`/`TIME` resolver, BFS/DFS/topological sort/centrality/cycle analysis.
  - `rules/`: Strategy pattern rules (`availability`, `capacity`, `inventory`, `power`, `staffing`, `schedule`, dynamic `RuleRegistry`).
  - `simulation/`: `SimulationState`, failure injector, BFS cascading propagation, immutable snapshots, recovery action executor, batch stress-tester, and event logger.
  - `scoring/`: Weighted normalized 0–100 impact calculator (with attendee deduplication) and vulnerability ranker.
  - `constraints/`: Budget, capacity, time, resource (with double-allocation check), and dependency validators.
  - `optimization/`: Google OR-Tools CP-SAT resource allocator with deterministic exact fallback.
- `app/core/`, `app/schemas/`, `app/models/`, `app/db/`, `app/repositories/`, `app/services/`, `app/integrations/`, `app/observability/`, `app/api/v1/`.

## Key API Endpoints (`/api/v1`)

| Domain | Endpoints |
|---|---|
| Health | `GET /health`, `GET /ready`, `GET /metrics` |
| Templates | `GET /templates`, `GET /templates/{occasion}`, `GET /templates/{occasion}/scenarios` |
| Events | `POST /events`, `GET /events`, `GET /events/{id}`, `PATCH /events/{id}`, `DELETE /events/{id}` |
| Graphs | `POST /events/{id}/graph`, `GET /events/{id}/graph`, `PUT /events/{id}/graph`, `POST /events/{id}/graph/validate` |
| Scenarios | `GET /events/{id}/scenarios` |
| Simulations | `POST /simulations`, `POST /simulations/batch`, `GET /simulations`, `GET /simulations/{id}`, `GET /simulations/{id}/logs`, `GET /events/{id}/simulations` |
| Recovery | `POST /simulations/{id}/recovery`, `POST /simulations/{id}/validate-plan`, `POST /simulations/{id}/optimize`, `POST /simulations/{id}/replay`, `GET /simulations/{id}/comparison` |
| Reports | `GET /simulations/{id}/report` |

## Testing

```bash
pytest
```
