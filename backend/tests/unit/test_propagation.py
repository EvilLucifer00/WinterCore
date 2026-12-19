from app.engine.graph.graph_builder import build_graph
from app.engine.simulation.batch_simulator import run_all_scenarios
from app.engine.simulation.simulator import run_simulation, simulate_recovery


def test_vendor_fails_without_backup(sample_event):
    res, _ = run_simulation(
        sample_event,
        {"type": "vendor_cancellation", "target_node": "food_vendor", "severity": 100},
    )
    assert res["node_statuses"]["food_vendor"] == "failed"
    assert res["node_statuses"]["food_service"] == "blocked"
    assert "food_service" in res["directly_affected"]


def test_vendor_fails_with_sufficient_active_backup(sample_event):
    event = dict(sample_event)
    event["resources"] = list(sample_event["resources"]) + [
        {
            "id": "backup_food_vendor",
            "name": "Active Standby Caterer",
            "type": "vendor",
            "backup_for": "food_vendor",
            "capacity": 6000,
            "activation_cost_inr": 25000,
            "activation_time_minutes": 15,
            "available": True,
            "availability_status": "active",
            "active": True,
        }
    ]
    res, _ = run_simulation(
        event,
        {"type": "vendor_cancellation", "target_node": "food_vendor", "severity": 100},
    )
    assert res["node_statuses"]["food_vendor"] == "recovering"
    assert res["node_statuses"]["food_service"] == "healthy"


def test_venue_unavailable_cascade_and_determinism(sample_event):
    scenario = {"type": "venue_unavailable", "target_node": "outdoor_venue", "severity": 95}
    res1, _ = run_simulation(sample_event, scenario, simulation_id="sim_det")
    res2, _ = run_simulation(sample_event, scenario, simulation_id="sim_det")

    assert res1["directly_affected"] == ["stage_setup"]
    assert res1["indirectly_affected"] == ["live_performance"]
    assert res1["impact_score"] == res2["impact_score"]
    assert res1["node_statuses"] == res2["node_statuses"]
    assert res1["failure_paths"] == res2["failure_paths"]


def test_recovery_branch_does_not_mutate_snapshot(sample_event):
    graph = build_graph(sample_event)
    _, snap = run_simulation(
        sample_event,
        {"type": "venue_unavailable", "target_node": "outdoor_venue", "severity": 95},
        graph=graph,
    )
    before_status = snap.state.nodes["outdoor_venue"].status
    assert before_status == "failed"

    simulate_recovery(
        graph,
        snap,
        {
            "actions": [
                {
                    "type": "CHANGE_VENUE",
                    "target": "outdoor_venue",
                    "resource_id": "indoor_backup",
                    "allocated_attendees": 3000,
                }
            ]
        },
    )
    # Original failure snapshot must remain untouched
    assert snap.state.nodes["outdoor_venue"].status == "failed"
    assert snap.state.nodes["stage_setup"].status == "blocked"


def test_batch_scenarios_no_state_leakage(sample_event):
    scenarios = [
        {"id": "venue_unavailable", "label": "Venue", "default_target_node": "outdoor_venue", "default_severity": 95},
        {"id": "vendor_cancellation", "label": "Vendor", "default_target_node": "food_vendor", "default_severity": 90},
    ]
    summary, runs = run_all_scenarios(sample_event, scenarios)
    assert summary["total_scenarios"] == 2
    venue_run = next(r for r, _ in runs if r["root_cause"] == "outdoor_venue")
    vendor_run = next(r for r, _ in runs if r["root_cause"] == "food_vendor")
    assert venue_run["node_statuses"]["food_vendor"] == "healthy"
    assert vendor_run["node_statuses"]["outdoor_venue"] == "healthy"
