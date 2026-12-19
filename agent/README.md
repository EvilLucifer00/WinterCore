# SeasonForge recovery agent

Run the agent independently from the `agent/` directory. The default configuration uses the
deterministic concert snapshot and mock planner. It needs no backend service or AWS account.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m pytest --cov=app --cov-report=term-missing
python -m ruff check app tests scripts
python -m scripts.run_demo
python -m uvicorn app.main:app --port 8001
```

Use `GET /api/v1/health` for liveness and the active adapter modes. Submit a recovery with the
fixture request or at `http://localhost:8001/docs`.

```powershell
Invoke-RestMethod -Method Post -Uri http://localhost:8001/api/v1/recovery `
  -ContentType application/json -InFile fixtures/recovery_request.json
```

The fixture first rejects a 5,000-person allocation to a 3,000-person venue. The planner then
proposes the second backup. The replay returns the fixture's measured improvement from 89 to
30 and its remaining schedule disruption. Each response includes the mode of each adapter,
attempt evidence, replay metrics, preventive recommendations and recorded operations.

The wedding fixture has two feasible venue backups with different costs and replay
impact scores. Set `ENABLE_OPTIMIZER=true` to exercise optimizer suggestions. The
controller validates and replays each suggestion before ranking it.

```powershell
$env:USE_MOCK_BACKEND = "true"
$env:USE_MOCK_MODEL = "true"
$env:ENABLE_OPTIMIZER = "true"
python -m scripts.run_demo --request fixtures/wedding_request.json
```

The wedding request defaults to `minimize_disruption`. Add
`"objective": "minimize_cost"` to a copy of the request to see the lower-cost
backup win using the same verified replay evidence.

## Real integration

Copy `.env.example` to `.env`. Set `AWS_REGION` and `BEDROCK_MODEL_ID` to a region and
tool-capable model available to the account. Use the AWS SDK credential chain. Run
`python -m scripts.test_model` to verify live tool calling and structured output.
Set `USE_MOCK_MODEL=false` to use Bedrock for recovery. The mock backend can remain enabled
when testing inference in isolation.

For the end-to-end integration set `USE_MOCK_BACKEND=false`, point `BACKEND_BASE_URL` at
the backend API prefix, and provide IDs from a real failed simulation. Use
`python -m scripts.run_demo --request path/to/recovery_request.json` to run the same API entry
point with custom IDs. Both mock flags must be false when `APP_ENV=production`.

The HTTP adapter implements the proposed snapshot, validation and replay contracts in
sections 6 and 7 of the plan. It expects a structured `simulation_not_found` error code for
a confirmed missing simulation and accepts it at the root, in `error`, or in `detail`.
An otherwise unclassified snapshot 404 is reported as upstream unavailable. Replay uses the
exact actions validated for that snapshot and checks its baseline, cost and activation time.

The HTTP contract tests exercise the backend adapter through a fixture transport. The
frontend calls the main backend's `/simulations/{id}/recovery` route and currently consumes
`recommended_plan_id`, `agent_activity`, and `candidates`. The agent returns
`recommended_plan`, `execution_history`, and `candidate_results`. The main backend integration
must translate those fields for the current UI, or the frontend and backend can agree on a
shared response contract. This checkout has no backend service implementation to verify against.
The optional optimizer adapter sends `snapshot_id` and `objective` to
`POST /simulations/{id}/optimize`. Its proposed response includes `snapshot_id`,
`status` (`suggestions`, `infeasible`, or `unavailable`), and `candidates` in the
same format used by the planner. Enable it for live traffic once the backend
implements that contract. Missing optimizer support still allows ordinary planning.

When Bedrock is available and a verified recovery has time and model calls
remaining, the agent can return a short `recommendation_explanation` based on
the selected replay. Replay fields and the preventive checklist provide the
authoritative details. Action support remains limited to `CHANGE_VENUE` until the
backend confirms additional actions.
