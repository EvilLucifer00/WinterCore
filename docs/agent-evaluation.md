# WinterCore recovery agent evaluation

The evaluation used the WinterCore checkout at `c990e8b`. The [benchmark runner](../agent/scripts/benchmark_recovery.py) and [benchmark results](agent-benchmark.json) are reproducible with the commands below.

## Automated tests

| Test scope | Result |
|---|---:|
| Agent pytest suite | 47/47 passed |
| Backend recovery integration suite | 6/6 passed |
| Agent statement coverage | 835/943 (88.5%) |
| Agent branch coverage | 176/240 (73.3%) |
| Agent combined coverage with branch tracking | 85.5% |
| Agent Ruff checks | Passed |

The agent suite checks API validation, snapshot and replay contracts, capacity, budgets, deadlines, duplicate plans, unknown resource IDs, tool and model call limits, timeout handling, and concurrent request isolation. A scripted Strands model exercised tool calling, structured output, provider failover, and the replay evidence passed to the explanation step.

## Simulator scenarios

The runner started two local FastAPI processes and let the agent call the simulator over HTTP. It used in-memory storage, the deterministic planner, and the agent's optimizer setting disabled. It ran 10 scenarios at each simulated audience size of 600, 3,500, and 5,000 attendees.

| Check | Result |
|---|---:|
| Expected scenario outcomes | 30/30 |
| Scenarios with a verified improving plan | 12/12 |
| Scenarios correctly returning no feasible plan | 18/18 |
| Infeasible candidates rejected before replay | 12/12 |
| Frozen snapshots unchanged after recovery | 30/30 |
| Dashboard endpoint returned matching agent evidence | 3/3 |
| API error behavior | 4/4 |

The scenario matrix included an undersized venue followed by a feasible alternative, exact capacity/budget/deadline limits, one-unit violations of those limits, a closed backup, no backup, an unsupported vendor failure, and both ranking objectives. The error cases covered malformed input (422), a missing simulation (404), a snapshot mismatch (409), and a stopped backend (503).

In the simulated 5,000-person venue failure, the agent rejected the undersized venue and replayed the feasible alternative. The backend impact score fell from **72 to 23** on a 0–100 scale, a **49-point reduction**. The replay recorded **0 affected attendees**, **30 minutes of remaining schedule delay**, and a cost of **₹80,000**.

With the same two feasible venues, the disruption objective picked the **₹80,000** option with a score of **23**. The cost objective picked the **₹25,000** option with a score of **29**, saving **₹55,000 (68.75%)** at the cost of **6 impact points** in the same simulated event.

### Feedback gap

All three deadline-only cases correctly rejected the plan. The backend sends `TIME_EXCEEDED` and the agent's preventive recommendation mapping looks for `DEADLINE_EXCEEDED`. The API therefore exposes the violation in candidate evidence while omitting the preventive recommendation for it.

## Initial concurrency benchmark

The load test rotated through the three reject-then-recover scenarios after a 30-request warm-up. Each call went through snapshot retrieval, candidate rejection, validation and replay on the simulator. The checks verified response schema, request and snapshot binding, the selected resource, replay evidence, and unique execution IDs. Measurements came from one Windows run on an Intel Core i5-12450H with Python 3.12.13, one process per service, and backend rate limiting disabled.

| Maximum requests in flight | Expected responses | p50 | p95 | Throughput |
|---:|---:|---:|---:|---:|
| 1 | 200/200 | 17.2 ms | 21.6 ms | 55.8 req/s |
| 10 | 200/200 | 86.2 ms | 124.5 ms | 109.7 req/s |
| 25 | 200/200 | 306.5 ms | 637.4 ms | 61.7 req/s |

These timings measure the local deterministic planning path with the real simulator.

## Sustained load and stress test

The [fixed-rate runner](../agent/scripts/benchmark_load.py) sends scheduled arrivals to the agent's local HTTP endpoint even when responses slow down. Each request exercises venue rejection, alternate venue validation, and replay against the running simulator. The test rotates among snapshots for 600, 3,500, and 5,000 attendees. Every success requires the expected result, correct request and snapshot binding, and a unique execution ID.

The test uses a benchmark target of **at least 99.9% correct outcomes and p95 latency at or below 250 ms**. Latency starts at the scheduled arrival and includes client-side dispatch lag. The runner counts timeouts, incorrect responses, HTTP errors, and arrivals refused at the 256-request client cap. It gives each scheduled request a 5-second deadline. The [results](agent-sustained-load.json) include per-stage and 10-second statistics, with optional CPU and resident-memory samples.

Both services run as single local processes. The simulator uses in-memory storage with rate limiting disabled, and the planner uses deterministic proposals. These measurements cover this workload and configuration.

| Stage | Scheduled rate | Duration | Correct / scheduled | p95, all outcomes | Target met |
|---|---:|---:|---:|---:|---|
| Baseline | 20 req/s | 20 s | 400/400 | 53 ms | Yes |
| Ramp | 50 req/s | 20 s | 1,000/1,000 | 58 ms | Yes |
| Ramp | 75 req/s | 20 s | 1,500/1,500 | 67 ms | Yes |
| Ramp | 100 req/s | 20 s | 1,024/2,000 | 5,011 ms | No |
| Stress | 150 req/s | 20 s | 539/3,000 | 5,008 ms | No |
| Stress | 200 req/s | 20 s | 703/4,000 | 5,005 ms | No |
| Post-stress recovery | 20 req/s | 20 s | 400/400 | 50 ms | Yes |
| Soak | 56 req/s | 180 s | 10,080/10,080 | 60 ms | Yes |

Across 22,380 scheduled arrivals after warm-up, 15,646 returned correct results, 4,715 were refused by the load generator's in-flight cap, 1,999 hit the client deadline, and 20 returned HTTP 503. The ramp first missed the benchmark target at **100 req/s**, where the agent process used a median **95% of one CPU core**. The 200 req/s stage also exposed load-generator saturation, with p99 dispatch lag of **3.19 s**. Its scheduled arrival rate describes the attempted workload.

The three-minute soak ran at 75% of the highest successful ramp rate, rounded down to 56 req/s. It recorded **23 ms p50, 60 ms p95, and 87 ms p99**. Every 10-second window passed its correctness and p95 targets. The agent and simulator used **87–98 MiB** and **101–104 MiB** of resident memory respectively during the soak. The Windows event loop logged a connection reset during cleanup after all stages finished. The runner wrote complete results and exited with code 0.

A [repeat run with fresh service processes](agent-load-recheck.json) used the same fixed-rate scheduler and scenarios to confirm the performance drop. At **75 req/s** for 30 seconds, **2,250/2,250** requests passed with **63 ms p95**. At **100 req/s** for 30 seconds, **816/3,000** passed and p95 reached **5,012 ms** across all outcomes. The immediate 15-second follow-up at **20 req/s** returned **300/300** correct responses with **53 ms p95**. Both runs met the configured test target at 75 req/s and missed it at 100 req/s.

## Live Groq smoke tests

Three authorized requests used `openai/gpt-oss-20b` through the Strands planner, with the repository's synthetic snapshot and replay fixtures as the backend. Each request returned HTTP 200, selected the expected venue for its objective, matched the expected fixture impact score, and returned an explanation.

| Fixture | Objective | Selected venue | Fixture impact | Cost | API latency |
|---|---|---|---:|---:|---:|
| Concert | Minimize disruption | `indoor_backup_b` | 89 → 30 | ₹80,000 | 5.606 s |
| Wedding | Minimize disruption | `indoor_backup_b` | 89 → 30 | ₹80,000 | 2.209 s |
| Wedding | Minimize cost | `indoor_backup_a` | 89 → 45 | ₹60,000 | 2.301 s |

The runner made one request per case through the agent's in-process API. These samples verify live inference and objective-specific venue selection on two fixtures. They provide individual latencies and explanation presence. Explanation factuality, live Bedrock inference, and deployed performance remain unmeasured.

## Reproduce locally

Use Python 3.12 with the dependencies from each service's `requirements-dev.txt`. Run the following from the respective service directories with the virtual environments in `.venv`.

```powershell
# agent/
./.venv/Scripts/python.exe -m pytest --cov=app --cov-branch --cov-report=term-missing
./.venv/Scripts/python.exe -m ruff check app tests scripts
./.venv/Scripts/python.exe -m scripts.benchmark_recovery --backend-python ../backend/.venv/Scripts/python.exe --requests 200 --output ../docs/agent-benchmark.json
./.venv/Scripts/python.exe -m scripts.benchmark_load --backend-python ../backend/.venv/Scripts/python.exe --output ../docs/agent-sustained-load.json

# backend/
$env:ENVIRONMENT = 'development'
$env:STORAGE_BACKEND = 'memory'
$env:AGENT_ENABLED = 'false'
./.venv/Scripts/python.exe -m pytest tests/integration/test_recovery_api.py -q
```
