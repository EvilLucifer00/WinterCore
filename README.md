<div align="center">

# WinterCore

**Plan the event. Break the plan. Know how to recover.**

Model event dependencies as directed graphs, simulate cascading failures before they happen, and generate constraint-validated recovery plans backed by replay evidence — not guesswork.

[![Next.js 16](https://img.shields.io/badge/Next.js-16-000000?style=flat-square&logo=next.js)](./frontend)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.168-009688?style=flat-square&logo=fastapi)](./backend)
[![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white)](./agent)
[![Strands Agents](https://img.shields.io/badge/Strands%20Agents-1.70-5A4FCF?style=flat-square)](./agent)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue?style=flat-square)](./LICENSE)

[Architecture](#architecture) · [What Makes It Unique](#what-makes-it-unique) · [Quick Start](#quick-start) · [Deployment](#deployment--timeout-budget) · [Sub-Projects](#repository-structure)

</div>
The entire WinterCore folder is present , create a beautiful and informative readme for the front page of the Repo containing important unique , necessary details , later we will deep dive into each sub foldersThe entire WinterCore folder is present , create a beautiful and informative readme for the front page of the Repo containing important unique , necessary details , later we will deep dive into each sub folders
---
The entire WinterCore folder is present , create a beautiful and informative readme for the front page of the Repo containing important unique , necessary details , later we will deep dive into each sub folders
## Overview

Large winter events — **music concerts**, **weddings**, and **Christmas carnivals** — run on tightly coupled arrangements: venues, power grids, rigging, catering, shuttles, heated shelters, and crew. A single failure rarely stays isolated.

**WinterCore** *(engine & agent service name: SeasonForge)* is a three-service system that lets organizers:

1. **Configure** an event via a 5-step wizard or jump straight into a built-in demo event.
2. **Visualize & edit** the full operational dependency graph (`ALL`, `ANY`, `CAPACITY`, `OPTIONAL`, and `TIME` edges).
3. **Simulate** single failures or batch stress-test scenarios to trace cascading propagation paths and rank vulnerabilities.
4. **Recover** with an autonomous AI planner whose proposals are strictly **validated against hard constraints** and **replayed on an immutable snapshot clone** before being recommended.
5. **Export** a preventive assessment report (JSON or Print/PDF) with before/after impact metrics and remaining risks.

---

## What Makes It Unique

- **Evidence-backed AI recovery:** The recovery agent proposes plans using resources in a captured simulation snapshot. Candidates pass backend constraint checks (`budget`, `capacity`, `time`, `availability`, `compatibility`, `duplicate allocation`) and replay on a snapshot clone before ranking. The agent uses the `X-Recovery-Contract: agent-v1` header for this workflow.
- **Deterministic, standalone simulation engine:** Located in `backend/app/engine/` with zero FastAPI or database dependencies — built on NetworkX `MultiDiGraph`, strategy-pattern operational rules (`availability`, `capacity`, `inventory`, `power`, `staffing`, `schedule`), BFS cascading failure propagation, and Google OR-Tools CP-SAT optimization (with deterministic exact fallback).
- **Weighted 0–100 normalized impact scoring:** Deduplicates affected attendees across cascading nodes and scores disruptions using configurable weights:

  | Factor | Weight |
  |---|---|
  | Critical disruption | `35%` |
  | Affected attendees | `25%` |
  | Schedule delay | `15%` |
  | Resource shortage | `15%` |
  | Budget overrun | `10%` |

- **Bounded, multi-provider AI agent with failover:** Built with **Strands Agents** and strict runtime guardrails (`MAX_PLAN_ATTEMPTS=3`, `MAX_TOOL_CALLS=12`, `MAX_MODEL_CALLS=12`, `MAX_ACTIONS_PER_PLAN=5`, `AGENT_TIMEOUT_SECONDS=60`). Supports **AWS Bedrock** (default live provider) and **Groq** (`openai/gpt-oss-20b` via OpenAI-compatible API), with optional `FALLBACK_MODEL_PROVIDER` failover that restarts a clean conversation on model errors.
- **Zero-cloud development modes:** The frontend (`NEXT_PUBLIC_USE_MOCKS=true`) and agent (`USE_MOCK_BACKEND=true`, `USE_MOCK_MODEL=true`) offer independent demos; the backend (`STORAGE_BACKEND=memory`) runs without Postgres. These modes need no AWS credentials or LLM keys.
- **Built-in multi-objective ranking:** Compare feasible recovery candidates under either `minimize_disruption` (default) or `minimize_cost` using measured replay evidence.

---

## Architecture

```mermaid
flowchart LR
    User(["Organizer / Browser"])
    FE["Frontend\nNext.js 16 + React Flow\n(Port 3000 / AWS Amplify)"]
    BE["Main Backend\nFastAPI + Simulation Engine\nNetworkX · OR-Tools · Postgres/Memory\n(Port 8000 / EC2 + Caddy HTTPS)"]
    AG["Recovery Agent\nFastAPI + Strands Agents\nBounded Planner & Verifier\n(Port 8001 / EC2 + Docker)"]
    LLM["LLM Provider\nAWS Bedrock or Groq\n(Optional Failover)"]

    User -->|"90s recovery timeout"| FE
    FE -->|"REST /api/v1"| BE
    BE -->|"POST /api/v1/recovery\n(75s timeout)"| AG
    AG -->|"X-Recovery-Contract: agent-v1\nsnapshot · validate-plan · replay · optimize\n(8s per call, 60s total budget)"| BE
    AG <-->|"Tool calling &\nstructured proposals"| LLM
```

### Snapshot-Bound Recovery Loop

1. **Load & freeze** — The agent fetches the simulation's immutable snapshot (`GET /api/v1/simulations/{id}/snapshot`) and verifies IDs match the request.
2. **Inspect & propose** — The planner (Bedrock, Groq, or deterministic mock) proposes a typed candidate plan using only configured resource and arrangement IDs.
3. **Validate** — The backend checks hard constraints and returns structured violations (e.g., `INSUFFICIENT_CAPACITY`, `BUDGET_EXCEEDED`, `DEADLINE_EXCEEDED`, `INCOMPATIBLE_RESOURCE`, `DUPLICATE_ALLOCATION`).
4. **Replay** — Feasible plans execute against a clone of the captured state and graph, producing measured before/after impact, cost, activation time, and remaining failures.
5. **Rank & explain** — The best verified plan is selected for the requested objective (`minimize_disruption` or `minimize_cost`), optionally accompanied by a concise LLM explanation grounded in the replay output.

> **Built-in concert fixture example:** For a 5,000-attendee outdoor venue failure, the planner first attempts a 3,000-capacity backup venue, receives a capacity rejection from validation, refines to the second backup venue, and verifies a replay drop in impact score from **`89 → 30`** (`affected_attendees: 0`, remaining schedule disruption: `20 min`).

> **Current agent scope:** The agent's proposal schema accepts `CHANGE_VENUE` actions. The backend has execution paths for additional recovery actions, which are not yet available through the agent planner.

---

## Repository Structure

```text
WinterCore/
├── frontend/               # Next.js 16 Event Resilience Command Center (see frontend/README.md)
│   ├── src/app/            # App Router pages (wizard, graph, simulate, vulnerabilities, recovery, report)
│   └── src/mocks/          # Standalone mock API & occasion templates (wedding, carnival, concert)
├── backend/                # FastAPI modular monolith & simulation engine (see backend/README.md)
│   ├── app/engine/         # Pure Python graph, rules, simulation, scoring, constraints, OR-Tools optimizer
│   ├── app/api/v1/         # REST API routes & OpenAPI docs
│   ├── app/integrations/   # External AI agent HTTP client
│   └── alembic/            # PostgreSQL schema migrations
├── agent/                  # Independent Strands-based recovery agent (see agent/README.md)
│   ├── app/                # FastAPI service, snapshot contract client, guardrailed planner & providers
│   ├── fixtures/           # Deterministic concert & wedding snapshots/replays
│   └── scripts/            # Demo runner & live model verification script
├── .github/workflow/       # CI/CD workflow drafts (nonstandard directory; see note below)
├── amplify.yml             # AWS Amplify build configuration for frontend
├── docker-compose.yml      # Empty placeholder; start each service separately
├── data/ · docs/ · infrastructure/
└── LICENSE                 # MIT License
```

Detailed service guides:
- **[`frontend/README.md`](./frontend/README.md)** — UI routes, mocks, and scripts
- **[`backend/README.md`](./backend/README.md)** — simulation engine modules, Postgres setup, and API reference
- **[`agent/README.md`](./agent/README.md)** — Strands workflow, Bedrock/Groq setup, optimizer mode, and integration contract

> **Repository status:** `docker-compose.yml` is empty. GitHub Actions does not discover the files under `.github/workflow/` until they are moved to `.github/workflows/`. The `data/`, `docs/`, and `infrastructure/` directories currently contain placeholders.

---

## Built-In Event Templates

| Template | Default Attendees | Default Budget | Emergency Budget | Venue Type |
|---|---:|---:|---:|---|
| **Winter Wedding** | 600 | ₹15,00,000 | ₹2,00,000 | Hybrid |
| **Christmas Carnival** | 3,500 | ₹12,00,000 | ₹1,50,000 | Outdoor |
| **Music Concert** | 5,000 | ₹10,00,000 | ₹1,00,000 | Outdoor |

---

## Quick Start

The frontend and agent have standalone mock modes. The backend defaults to in-memory storage. Use Node.js 22 for the frontend (as specified in `amplify.yml`) and Python 3.12 or newer for the Python services. Run the commands below from the `WinterCore` root, with each service in its own terminal.

### 1. Frontend (`http://localhost:3000`)

```bash
cd frontend
npm ci
npm run dev
```

Copy `frontend/.env.example` to `frontend/.env.local`. Keep `NEXT_PUBLIC_USE_MOCKS=true` for standalone demo mode, or set `NEXT_PUBLIC_USE_MOCKS=false` and `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000/api/v1` to connect to the live backend.

### 2. Backend (`http://localhost:8000/docs`)

```bash
cd backend
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows:     .\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
uvicorn app.main:app --reload --port 8000
```

Defaults to zero-setup in-memory storage (`STORAGE_BACKEND=memory`). Switch to PostgreSQL with `STORAGE_BACKEND=postgres`, `DATABASE_URL`, and `alembic upgrade head`.

### 3. Recovery Agent (`http://localhost:8001/docs`)

```bash
cd agent
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows:     .\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
python -m scripts.run_demo
python -m uvicorn app.main:app --port 8001
```

Check liveness and active adapter modes at `GET http://localhost:8001/api/v1/health`.

### Connecting All 3 Services Locally

| Service | Key Environment Variables |
|---|---|
| **Frontend** (`frontend/.env.local`) | `NEXT_PUBLIC_USE_MOCKS=false`, `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000/api/v1` |
| **Backend** (`backend/.env`) | `AGENT_ENABLED=true`, `AGENT_BASE_URL=http://127.0.0.1:8001`, `AGENT_TIMEOUT_SECONDS=75` |
| **Agent** (`agent/.env`) | `USE_MOCK_BACKEND=false`, `BACKEND_BASE_URL=http://127.0.0.1:8000/api/v1`, `AGENT_TIMEOUT_SECONDS=60`, plus Bedrock or Groq credentials when `USE_MOCK_MODEL=false` |

> `APP_ENV=production` on the agent enforces `USE_MOCK_BACKEND=false` and `USE_MOCK_MODEL=false` at startup.

---

## Deployment & Timeout Budget

WinterCore is designed for decoupled deployment across AWS services (Dockerfiles are included for all three apps, plus `amplify.yml` for the frontend):

| Component | Recommended Hosting | Container Port | Timeout Setting |
|---|---|---:|---|
| **Frontend** | AWS Amplify (`amplify.yml`) | `3000` | `90s` recovery request timeout |
| **Main Backend** | EC2 + Docker behind Caddy HTTPS (or ALB) | `8000` | `AGENT_TIMEOUT_SECONDS=75` *(proxy idle/read timeout ≥ 90s)* |
| **Recovery Agent** | Separate EC2 + Docker (`agent/Dockerfile`) | `8001` | `AGENT_TIMEOUT_SECONDS=60`, `BACKEND_TIMEOUT_SECONDS=8` |

Timeouts are strictly nested (`90s → 75s → 60s → 8s`) so the inner service always returns a clean, structured error envelope before an outer caller disconnects.

### AWS recovery path and time budget

```mermaid
sequenceDiagram
    autonumber
    actor Organizer
    box AWS deployment
        participant Amplify as Amplify Hosting<br/>Next.js frontend
        participant Backend as EC2 backend<br/>FastAPI + simulation
        participant Agent as EC2 agent<br/>Strands planner
        participant Bedrock as Amazon Bedrock<br/>live model
    end
    Organizer->>Amplify: Request recovery for a simulation
    Note over Amplify,Backend: Frontend request timeout: 90 s
    Amplify->>Backend: POST /api/v1/simulations/{id}/recovery
    Backend->>Agent: POST /api/v1/recovery
    Note over Backend,Agent: Backend to agent timeout: 75 s
    Agent->>Backend: Fetch captured snapshot
    Note over Agent,Bedrock: Agent workflow budget: 60 s
    Agent->>Bedrock: Propose a typed recovery plan
    Bedrock-->>Agent: Candidate actions
    loop Each candidate
        Agent->>Backend: Validate plan and replay snapshot
        Note over Agent,Backend: Per backend call timeout: 8 s
        Backend-->>Agent: Constraint results and measured impact
    end
    Agent-->>Backend: Ranked, replay-backed result
    Backend-->>Amplify: Recovery response
    Amplify-->>Organizer: Before/after impact and remaining risks
```

The labels are **configured timeout ceilings, not expected elapsed durations**. This diagram shows the Bedrock live-model path; the agent can instead use Groq, and local mock mode makes no model-provider call. Amplify serves the frontend, while the backend and agent are separate EC2 deployments in the suggested AWS layout. The agent should be reachable only by the backend.

### Production Agent Env (EC2)

```env
APP_ENV=production
BACKEND_BASE_URL=https://<backend-host>/api/v1
MODEL_PROVIDER=groq
GROQ_MODEL_ID=openai/gpt-oss-20b
GROQ_API_KEY=<runtime-secret>
USE_MOCK_BACKEND=false
USE_MOCK_MODEL=false
AGENT_TIMEOUT_SECONDS=60
BACKEND_TIMEOUT_SECONDS=8
```

Keep the agent endpoint private to the backend in deployment. Keep credentials in runtime environment variables rather than committed `.env` files.

---

## Tech Stack

| Layer | Technologies |
|---|---|
| **Frontend** | Next.js 16 (App Router), React 19, Tailwind CSS v4, `@xyflow/react`, `@dagrejs/dagre`, Zustand, TanStack Query, React Hook Form + Zod, Recharts, Motion, Three.js, Lucide React, Sonner |
| **Backend & Engine** | FastAPI, Pydantic v2, NetworkX (`MultiDiGraph`), Google OR-Tools (CP-SAT), SQLAlchemy + asyncpg + Alembic (PostgreSQL), Redis (shared rate limiting), structlog, Prometheus client |
| **AI Recovery Agent** | Strands Agents (`strands-agents`), AWS Bedrock (`boto3`), Groq (OpenAI-compatible client), FastAPI, `pydantic-settings`, `httpx` |
| **Infrastructure & QA** | Docker, AWS Amplify, AWS EC2, Caddy, Vitest, ESLint, pytest, pytest-cov, Ruff |

---

## Key Frontend Routes & Backend API

| Frontend Route | Purpose |
|---|---|
| `/` | Landing page & live demo preview |
| `/events` · `/events/new` | Events directory & 5-step creation wizard |
| `/events/[eventId]/graph` | Interactive dependency graph editor |
| `/events/[eventId]/simulate` | Cascading failure simulation command center |
| `/events/[eventId]/vulnerabilities` | Batch scenario vulnerability ranking |
| `/simulations/[simulationId]/recovery` | AI recovery execution, rejections & before/after replay |
| `/simulations/[simulationId]/report` | Preventive assessment report (JSON & Print/PDF) |
| `/history` | Simulation history |

Backend REST API is served under `/api/v1` (interactive docs at `/docs`): `health` / `ready` / `metrics`, `templates`, `events`, `graph`, `scenarios`, `simulations` (single & batch), `recovery` / `validate-plan` / `optimize` / `replay` / `comparison`, and `report`. See [`backend/README.md`](./backend/README.md) for the full endpoint table.

---

## Testing & Verification

```bash
# Frontend
cd frontend && npm run lint && npm test && npm run build

# Backend
cd backend && pytest

# Agent
cd agent && python -m pytest --cov=app --cov-report=term-missing && python -m ruff check app tests scripts
```

---

## Roadmap & Next Deep Dives

- Sub-folder deep dives and expanded architecture notes for `frontend/`, `backend/`, and `agent/`
- Additional executable recovery actions beyond `CHANGE_VENUE`
- Complete CI/CD workflows under `.github/workflow/` and full `docker-compose.yml` orchestration

---

## License

Released under the [MIT License](./LICENSE).
