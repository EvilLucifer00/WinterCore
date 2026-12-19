from app.engine.rules.inventory_rule import InventoryRule
from app.engine.rules.rule_registry import default_rule_registry
from app.engine.simulation.state import NodeState, SimulationState


def test_merchandise_shortage_calculation():
    node = NodeState(
        node_id="merch",
        label="Merch Booth",
        type="merchandise",
        available_resources={"stock": 1000},
        allocated_resources={"expected_demand": 1500},
        attributes={"stock": 1000, "expected_demand": 1500},
    )
    state = SimulationState(event_id="evt_1", nodes={"merch": node})
    ev = InventoryRule().evaluate(node, state)
    assert ev.passed is False
    assert ev.shortage == 500
    assert ev.status.value == "degraded"


def test_rule_registry_dynamic_selection():
    node = NodeState(node_id="vip", label="VIP Cabin", type="vip_cabin")
    rule_names = [r.name for r in default_rule_registry.get_rules_for_node(node)]
    assert "capacity_rule" in rule_names
    assert "power_rule" in rule_names
    assert "staffing_rule" in rule_names
