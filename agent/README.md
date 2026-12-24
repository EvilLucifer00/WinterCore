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

Bedrock is the default live model provider. If Bedrock has no usable quota, set
`MODEL_PROVIDER=groq`, `GROQ_MODEL_ID=openai/gpt-oss-20b`, and `GROQ_API_KEY`
in the ignored `.env`. Keep `USE_MOCK_MODEL=false` for live inference and use
`USE_MOCK_BACKEND=true` to test with fixture data.

To try Bedrock first and switch to Groq on a model failure, set
`MODEL_PROVIDER=bedrock` and `FALLBACK_MODEL_PROVIDER=groq`, and configure both
providers. The planner logs `model_failover`, starts a fresh model conversation,
and uses the backup for the rest of that recovery. The providers share the
same workflow limits. Switching providers sends the recovery context to the new
provider. Enable Groq only if the data and submission requirements allow it.

Run `python -m scripts.test_model --provider groq` to test Groq directly, then
`python -m scripts.run_demo` to test the configured provider order and recovery.

Copy `.env.example` to `.env`. Set `AWS_REGION` and `BEDROCK_MODEL_ID` to a region and
tool-capable model available to the account. Use the AWS SDK credential chain. Run
`python -m scripts.test_model` to verify live tool calling and structured output.
Set `USE_MOCK_MODEL=false` to use Bedrock for recovery. The mock backend can remain enabled
when testing inference in isolation.

For an end-to-end local run, configure the agent with `USE_MOCK_BACKEND=false` and
`BACKEND_BASE_URL=http://127.0.0.1:8000/api/v1`. Configure the backend with
`AGENT_ENABLED=true`, `AGENT_BASE_URL=http://127.0.0.1:8001` and a timeout at least
as long as the agent's `AGENT_TIMEOUT_SECONDS`. Start each service from its own directory.
Both mock flags must be false when `APP_ENV=production`.

Create a venue failure simulation with a configured backup resource of `type: venue`,
linked to the failed venue and sized for the full audience. Call the backend's
`POST /api/v1/simulations/{id}/recovery`, the same route the frontend uses. To call the
agent directly, use `python -m scripts.run_demo --request path/to/recovery_request.json`
with the real event, simulation and snapshot IDs.

The backend implements the snapshot route from sections 6 and 7 of the plan. The agent
uses `X-Recovery-Contract: agent-v1` on validation, replay and optimization to request
snapshot-bound evidence while the frontend keeps its existing response format. Replay
revalidates the action and runs on a clone of the captured state and graph. The optimizer
offers single-venue suggestions through the same contract. Simulations created before
graph capture was added must be rerun for agent recovery.

The agent renders `recommendation_explanation` directly from the selected replay. It preserves measured impact, delay, activation time, costs and remaining facility statuses. GPT-OSS on Groq uses a strict JSON schema that contains the current eligible backup venue IDs. The agent checks selections again before validation and replay. An invalid model output can receive one corrective retry per execution within the existing limits. Action support remains limited to `CHANGE_VENUE` until the backend confirms additional actions.
