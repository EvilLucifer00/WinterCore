# SeasonForge benchmarks

Run commands from the WinterCore repository root. The suite uses Python 3.12 or later, HTTPX asynchronous virtual users, Matplotlib for reports, and the existing backend and agent services. Keep their dependencies in their own virtual environments. The runner detects `backend/.venv` and `agent/.venv`. Set `SEASONFORGE_BACKEND_PYTHON` and `SEASONFORGE_AGENT_PYTHON` to point to other interpreters with the respective service dependencies. The benchmark client depends on `benchmarks/requirements.txt`.

```powershell
python -m pip install -r benchmarks/requirements.txt
python benchmarks/run_benchmarks.py --suite performance workflow --profile smoke --case-limit 1 --reports-dir benchmarks/reports/smoke
python benchmarks/run_benchmarks.py --profile baseline --reports-dir benchmarks/reports
```

Local runs bind each service to an ephemeral loopback port, select in-memory storage and use the deterministic planner with the real HTTP backend adapter. The workload creates scoped synthetic events and verifies their deletion and the loss of simulation visibility from that workspace. In-memory simulation records last until the isolated local server exits. Graph trials use the engine directly under the backend interpreter. `scenario_labels.json` records the exact labelled requests before per-run IDs and privacy markers are added.

## Deployed baselines

```powershell
python benchmarks/run_benchmarks.py --suite performance --backend-url $env:SEASONFORGE_BACKEND_URL --environment production --profile baseline --users 1 5 --rps 2 --ramp 2 --hold 18 --request-budget 75 --timeout 10 --reports-dir benchmarks/reports/deployed
```

Use an application API base URL. The runner makes one health preflight request before the load profile. The read-only workload alternates health and template reads. The ramp and hold apply per stage. The per-run dispatch ceiling and request budget bound traffic across all load stages. The stage table shows actual in-flight requests alongside configured virtual users. An observed peak below the user target makes that stage ineligible for the sustainable-concurrency claim. Remote CPU and process RSS require deployment telemetry access.

```powershell
python benchmarks/run_benchmarks.py --suite performance --profile stress --estimate-only
```

Smoke, baseline, load, stress, spike, soak and concurrent presets live in [config/profiles.json](config/profiles.json). Tune them with `--users`, `--ramp`, `--hold`, `--rps`, `--request-budget`, `--timeout`, `--error-window`, `--max-error-rate`, `--max-cpu-pct`, `--max-rss-mib` and `--max-p95-ms`. An interrupted stage drains in-flight requests up to the request timeout. Use `--heavy-approved` only after the test has been explicitly authorized. Check the proposed request cap, arrival rate, duration and concurrency with `--estimate-only` first.

The `concurrent` profile dispatches synchronized batches sized to the active stage. The dispatch rate controls spacing between batches, so requests within a batch start together. Sustainable-concurrency claims require at least 90% of the hold at the target overlap as sampled by the runner, plus enough samples and threshold compliance.

Use `--remote-writes` only for an authorized deployment where run-scoped synthetic events can be created and removed. The writable workflow runs serially and caps request dispatch with `--rps`. It includes budgeted recovery only with positive `--live-request-cap` and `--live-token-cap`, provider and model labels, verified total input and output token bounds across provider calls and fallback for a single recovery, prices per million tokens, and a USD spend limit. Recovery, comparison and report requests each reserve the full estimate because each can invoke a model on a cache miss. These reservations depend on the supplied deployment bounds. A live response with incomplete usage telemetry cannot establish actual provider spend. Provide deployment bearer access via `SEASONFORGE_API_TOKEN` if required, keeping it out of command-line arguments and report files.

Use `--workflow-graph-only --case-limit 1` with the workflow suite to smoke-test event and graph round trips and event cleanup without creating any simulation record.

## Interpretation

- The 140 prelabelled configurations comprise 120 agent-eligible tasks and 20 graph or schema checks. Two synthetic privacy cases are tracked separately. Agent replay verifies the supported venue substitution and no-plan outcomes. Multi-root failure coverage uses a standalone graph harness. Live model quality requires corresponding live observations.
- The recovery route caches results by simulation ID. Each timed public recovery call uses a new simulation. Direct agent measurements run separately and record the first request after local startup and subsequent requests. Operation durations and planner-call counts come from application traces. The buffered public APIs expose neither TTFT nor TTLT. Provider usage and generation speed require provider telemetry.
- Graph trials use seeded required-edge fixtures and independent ground truth. Dense fixtures use a wider bounded fan-in. Peak Python allocations come from a separate execution. Reports list recursion or correctness failures by topology and size. Engine size results do not establish API capacity.
- Privacy reports record only synthetic marker categories, with expected input echoes annotated. Source inspection and validation checks cover ordinary security controls. Application PII detection and redaction metrics require an implemented detector or redactor.
- Percentiles use linear interpolation, with p90, p95 and p99 published at 10, 20 and 100 successful observations respectively. Conservative baseline throughput at a configured rate is sampled throughput under that rate ceiling. Failed requests remain in the denominators.

See [PLAN.md](PLAN.md) for the repository audit and [reports/benchmark_summary.md](reports/benchmark_summary.md) for measured artifacts. Pass `--help` for the full list of flags. Flags take precedence over `SEASONFORGE_*` environment settings.

## Privacy regression

Run the two original fixtures and the separate 128-case expanded cohort against the local backend and mock planner. `--require-clean` returns a failing exit code if a screened surface exposes a marker. Both runs also require completed workflows, captured observations, and passing operational checks.

```powershell
python benchmarks/run_privacy.py --cohort original --output benchmarks/reports/privacy_original_after.json --require-clean
python benchmarks/run_privacy.py --cohort expanded --output benchmarks/reports/privacy_expanded.json --require-clean
```

The [privacy remediation report](reports/security_report.md) links the before and after results and the separate expanded results. Use a fresh `--reports-dir` when regenerating the general benchmark reports to retain the historical and remediation reports.
