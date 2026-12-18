# WinterCore Frontend (Next.js App Router + JavaScript)

User-facing Event Resilience Command Center for **WinterCore**, built with Next.js 16 (App Router, JavaScript), Tailwind CSS v4, `@xyflow/react` + `@dagrejs/dagre`, Zustand, TanStack Query, React Hook Form + Zod, Recharts, Motion, Lucide React, and Sonner.

## Quick Start

```bash
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) and click **Try Demo Event** to jump straight into the Winter Solstice Music Festival simulation command center, or click **Create Event** to run the 5-step configuration wizard.

## Environment Variables

Copy `.env.example` to `.env.local`:

```env
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000/api/v1
NEXT_PUBLIC_USE_MOCKS=true
NEXT_PUBLIC_APP_NAME=WinterCore
```

- `NEXT_PUBLIC_USE_MOCKS=true` enables full standalone operation via `src/mocks/mockApi.js`.
- Set `NEXT_PUBLIC_USE_MOCKS=false` when connecting to the FastAPI backend.

## Key Routes

- `/` — Landing page & live demo preview
- `/events` — Configured & demo events directory
- `/events/new` — 5-step Event Creation Wizard (Occasion, Details, Dynamic Checklist, Resources/Backups, Review)
- `/events/[eventId]/graph` — Dependency Graph Review & Dependency Editor
- `/events/[eventId]/simulate` — Simulation Command Center (cascading failure playback & logs)
- `/events/[eventId]/vulnerabilities` — Batch Failure Scenario Vulnerability Ranking
- `/simulations/[simulationId]/recovery` — Agentic AI Recovery Dashboard, Constraint Rejections & Before/After Comparison
- `/simulations/[simulationId]/report` — Preventive Assessment Report (JSON export + Print/PDF)
- `/history` — Simulation History

## Scripts

- `npm run dev` — Start development server
- `npm run build` — Production build
- `npm run lint` — ESLint checks
- `npm test` — Run Vitest unit tests
