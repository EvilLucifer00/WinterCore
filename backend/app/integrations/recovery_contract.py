"""Translate the frozen simulator state and verified results at the agent boundary."""

from uuid import uuid4

from fastapi import HTTPException

from app.engine.constraints.validator import validate_recovery_plan
from app.engine.optimization.solver import optimize_resource_allocation
from app.engine.simulation.simulator import compare_simulations, simulate_recovery
from app.schemas.recovery import RecoveryResponse


DISRUPTED = {"failed", "blocked", "degraded"}
METRICS = ("affected_attendees", "disrupted_arrangements", "schedule_delay_minutes")


def venues(state):
    return {
        resource.resource_id: resource
        for resource in state.resources.values()
        if resource.type == "venue" and resource.backup_for == state.root_cause
    }


def baseline(sim):
    return {
        "impact_score": sim["impact_score"],
        "affected_attendees": sim["affected_attendees"],
        "schedule_delay_minutes": sim["schedule_delay_minutes"],
        "disrupted_arrangements": sum(s in DISRUPTED for s in sim["node_statuses"].values()),
    }


def snapshot_payload(sim, snapshot):
    state = snapshot.state
    graph = snapshot.metadata["graph"]
    return {
        "event_id": snapshot.event_id,
        "simulation_id": snapshot.simulation_id,
        "snapshot_id": snapshot.snapshot_id,
        "event": {
            "name": state.event_name,
            "occasion": snapshot.metadata["occasion"],
            "expected_attendees": state.expected_attendees,
            "emergency_budget_inr": state.remaining_emergency_budget(),
            "time_until_event_minutes": state.time_until_event_minutes,
        },
        "failure": {
            "type": state.scenario["type"],
            "cause": state.scenario.get("cause") or "",
            **{
                key: sim[key]
                for key in (
                    "root_cause",
                    "directly_affected",
                    "indirectly_affected",
                    "failure_paths",
                )
            },
        },
        "graph": {
            "nodes": [
                {"id": node.node_id, "label": node.label, "status": node.status}
                for node in state.nodes.values()
            ],
            "edges": [
                {
                    "id": key,
                    "source": source,
                    "target": target,
                    "type": data.get("type", "all_required"),
                    "required": data["required"],
                }
                for source, target, key, data in graph.edges(keys=True, data=True)
            ],
        },
        "resources": [
            {
                "id": r.resource_id,
                "type": r.type,
                "capacity": int(r.remaining_capacity),
                "activation_cost_inr": r.activation_cost_inr,
                "activation_time_minutes": r.activation_time_minutes,
                "available": r.available and r.remaining_quantity > 0,
                "backup_for": r.backup_for,
                "suitable_for": [],
            }
            for r in venues(state).values()
        ],
        "supported_actions": ["CHANGE_VENUE"]
        if state.nodes[state.root_cause].type == "venue"
        else [],
        "metrics_before": baseline(sim),
    }


def validate(snapshot, actions):
    state = snapshot.state
    resources = venues(state)
    if len(actions) != 1 or any(
        set(action) != {"type", "target", "resource_id", "allocated_attendees"}
        or action["type"] != "CHANGE_VENUE"
        or action["target"] != state.root_cause
        or state.nodes[state.root_cause].type != "venue"
        or action["resource_id"] not in resources
        or action["allocated_attendees"] != state.expected_attendees
        or state.expected_attendees <= 0
        for action in actions
    ):
        return {
            "snapshot_id": snapshot.snapshot_id,
            "is_feasible": False,
            "violations": [
                {
                    "type": "INVALID_ACTION",
                    "message": "Provide one configured venue change for all attendees.",
                }
            ],
        }
    result = validate_recovery_plan(state, actions, graph=snapshot.metadata["graph"])
    action = actions[0]
    resource = resources[action["resource_id"]]
    if result["is_feasible"] and resource.remaining_capacity < state.expected_attendees:
        result["is_feasible"] = False
        result["violations"] = [
            {
                "type": "INSUFFICIENT_CAPACITY",
                "resource_id": resource.resource_id,
                "required": state.expected_attendees,
                "available": resource.remaining_capacity,
                "shortage": state.expected_attendees - resource.remaining_capacity,
            }
        ]
    result.pop("warnings", None)
    for violation in result["violations"]:
        violation.pop("unit", None)
    return {"snapshot_id": snapshot.snapshot_id, **result}


def replay(sim, snapshot, actions):
    if not validate(snapshot, actions)["is_feasible"]:
        raise HTTPException(422, "Recovery actions are infeasible on this snapshot")
    result = simulate_recovery(snapshot.metadata["graph"], snapshot, {"actions": actions})
    return {
        "snapshot_id": snapshot.snapshot_id,
        "replay_id": f"replay_{uuid4().hex}",
        "status": "completed",
        "impact_before": sim["impact_score"],
        "impact_after": result["impact_score"],
        "cost_inr": result["recovery_cost_inr"],
        "activation_time_minutes": result["activation_time_minutes"],
        "metrics_after": {key: result[key] for key in METRICS},
        "remaining_failures": [
            node for node, status in result["node_statuses"].items() if status in DISRUPTED
        ],
        "node_statuses": result["node_statuses"],
    }


def optimize(snapshot):
    state = snapshot.state
    result = optimize_resource_allocation(
        state,
        required_capacity=state.expected_attendees,
        allow_split_sessions=False,
        candidate_resource_ids=[
            r.resource_id
            for r in venues(state).values()
            if r.remaining_capacity >= state.expected_attendees
        ],
    )
    plans = []
    if result.is_feasible and len(result.actions) == 1:
        action = {**result.actions[0], "allocated_attendees": state.expected_attendees}
        if validate(snapshot, [action])["is_feasible"]:
            plans = [
                {
                    "title": "Optimizer venue suggestion",
                    "summary": "Use the selected backup venue.",
                    "actions": [action],
                }
            ]
    return {
        "snapshot_id": snapshot.snapshot_id,
        "status": "suggestions" if plans else "infeasible",
        "candidates": plans,
    }


def frontend_payload(sim, snapshot, response):
    if response.get("data_mode") != "real" or any(
        response.get(key) != getattr(snapshot, key)
        for key in ("event_id", "simulation_id", "snapshot_id")
    ):
        raise ValueError("Agent response does not match the backend snapshot")
    recommended = response["recommended_plan"]
    plan_id = recommended["candidate_id"] if recommended else None
    before = {**baseline(sim), "recovery_cost_inr": 0}
    after, statuses, activated = before, sim["node_statuses"], []
    candidates = []
    for record in response["candidate_results"]:
        candidate, validation, result = record["candidate"], record["validation"], record["replay"]
        violations = record["violations"]
        if record["candidate_id"] == plan_id and result:
            after = {
                **result["metrics_after"],
                "impact_score": result["impact_after"],
                "recovery_cost_inr": result["cost_inr"],
            }
            statuses = result["node_statuses"]
            activated = [a["target"] for a in candidate["actions"]]
        candidates.append(
            {
                "plan_id": record["candidate_id"],
                "title": candidate["title"],
                "is_feasible": bool(validation and validation["is_feasible"]),
                "status": record["status"],
                "actions": candidate["actions"],
                "estimated_cost_inr": validation.get("estimated_cost_inr") if validation else None,
                "activation_time_minutes": validation.get("activation_time_minutes")
                if validation
                else None,
                "impact_score_after": record["impact_after"],
                "remaining_disruption": ", ".join(result["remaining_failures"]) if result else "",
                "required_resources": [a["resource_id"] for a in candidate["actions"]],
                "violations": [{**v, "shortage": v["shortage"] or 0} for v in violations],
                "rejection_reason": violations[0]["message"] if violations else None,
            }
        )
    return RecoveryResponse.model_validate(
        {
            "event_id": snapshot.event_id,
            "simulation_id": snapshot.simulation_id,
            "recovery_status": response.get("status"),
            "termination_reason": response.get("termination_reason"),
            "unresolved_reason": response.get("unresolved_reason"),
            "recommended_plan_id": plan_id,
            "candidates": candidates,
            "agent_activity": [
                {
                    "step": step["sequence"],
                    "tool": step["operation"],
                    "label": step["operation"].replace("_", " ").capitalize(),
                    "status": step["status"],
                    "duration_ms": step["duration_ms"],
                    "summary": step["status"],
                }
                for step in response["execution_history"]
            ],
            "comparison": compare_simulations(before, after),
            "recovered_graph_state": statuses,
            "activated_backup_nodes": activated,
        }
    ).model_dump(mode="json")
