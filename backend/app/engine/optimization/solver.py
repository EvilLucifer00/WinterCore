"""OR-Tools CP-SAT solver for backup resource allocation with exact Python fallback."""

from __future__ import annotations

from itertools import product
from typing import Optional

from app.engine.optimization.objective import OptimizationObjective
from app.engine.optimization.resource_allocator import build_allocation_actions
from app.engine.optimization.solution import OptimizationSolution
from app.engine.simulation.state import ResourceState, SimulationState


def _solve_with_ortools(
    candidates: list[ResourceState],
    required_capacity: int,
    budget_inr: int,
    max_time_minutes: int,
    objective: OptimizationObjective,
) -> Optional[tuple[list[ResourceState], bool, int]]:
    try:
        from ortools.sat.python import cp_model
    except ImportError:
        return None

    model = cp_model.CpModel()
    x_vars = []
    for i, res in enumerate(candidates):
        max_qty = max(1, int(res.available_quantity))
        x_vars.append(model.NewIntVar(0, max_qty, f"res_{i}"))

    # Budget constraint
    model.Add(
        sum(x_vars[i] * int(round(candidates[i].activation_cost_inr)) for i in range(len(candidates)))
        <= budget_inr
    )

    # Activation time constraint: forbid selecting resources that miss deadline
    for i, res in enumerate(candidates):
        if int(round(res.activation_time_minutes)) > max_time_minutes:
            model.Add(x_vars[i] == 0)

    # Total allocated capacity and unresolved demand slack
    total_cap = sum(x_vars[i] * int(round(candidates[i].capacity)) for i in range(len(candidates)))
    unresolved = model.NewIntVar(0, max(0, required_capacity), "unresolved")
    model.Add(unresolved >= required_capacity - total_cap)

    total_cost = sum(
        x_vars[i] * int(round(candidates[i].activation_cost_inr)) for i in range(len(candidates))
    )
    total_time = sum(
        x_vars[i] * int(round(candidates[i].activation_time_minutes)) for i in range(len(candidates))
    )

    model.Minimize(
        objective.unresolved_demand_weight * unresolved
        + objective.cost_weight * total_cost
        + objective.activation_time_weight * total_time
    )

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 5.0
    status = solver.Solve(model)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return None

    selected: list[ResourceState] = []
    for i, res in enumerate(candidates):
        qty = int(solver.Value(x_vars[i]))
        for _ in range(qty):
            selected.append(res)
    return selected, status == cp_model.OPTIMAL, int(solver.Value(unresolved))


def _solve_exact_fallback(
    candidates: list[ResourceState],
    required_capacity: int,
    budget_inr: int,
    max_time_minutes: int,
    objective: OptimizationObjective,
) -> tuple[list[ResourceState], bool, int]:
    """Deterministic exact branch-and-bound / enumeration for small candidate pools."""
    eligible = [
        (res, max(1, int(res.available_quantity)))
        for res in candidates
        if int(round(res.activation_time_minutes)) <= max_time_minutes
    ]
    if not eligible:
        return [], True, max(0, required_capacity)

    # Guard against combinatorial explosion for huge pools with greedy ranking
    total_combos = 1
    for _, max_q in eligible:
        total_combos *= max_q + 1

    best_score: Optional[tuple[int, int, int]] = None
    best_selection: list[ResourceState] = []
    best_unresolved = max(0, required_capacity)

    if total_combos <= 16384:
        ranges = [range(max_q + 1) for _, max_q in eligible]
        for counts in product(*ranges):
            cost = sum(counts[i] * int(round(eligible[i][0].activation_cost_inr)) for i in range(len(eligible)))
            if cost > budget_inr:
                continue
            cap = sum(counts[i] * int(round(eligible[i][0].capacity)) for i in range(len(eligible)))
            unresolved = max(0, required_capacity - cap)
            total_time = sum(
                counts[i] * int(round(eligible[i][0].activation_time_minutes))
                for i in range(len(eligible))
            )
            obj_val = (
                objective.unresolved_demand_weight * unresolved
                + objective.cost_weight * cost
                + objective.activation_time_weight * total_time
            )
            score = (obj_val, cost, total_time)
            if best_score is None or score < best_score:
                best_score = score
                best_unresolved = unresolved
                best_selection = [
                    eligible[i][0] for i in range(len(eligible)) for _ in range(counts[i])
                ]
        return best_selection, True, best_unresolved

    # Greedy fallback for very large pools
    ranked = sorted(
        eligible,
        key=lambda item: (
            item[0].activation_cost_inr / max(1.0, item[0].capacity),
            item[0].activation_time_minutes,
        ),
    )
    spent = 0
    covered = 0
    selection: list[ResourceState] = []
    for res, max_q in ranked:
        for _ in range(max_q):
            cost = int(round(res.activation_cost_inr))
            if spent + cost <= budget_inr and covered < required_capacity:
                selection.append(res)
                spent += cost
                covered += int(round(res.capacity))
    return selection, False, max(0, required_capacity - covered)


def optimize_resource_allocation(
    state: SimulationState,
    budget_inr: Optional[float] = None,
    required_capacity: Optional[float] = None,
    max_activation_time_minutes: Optional[float] = None,
    candidate_resource_ids: Optional[list[str]] = None,
    allow_split_sessions: bool = True,
    objective: Optional[OptimizationObjective] = None,
) -> OptimizationSolution:
    """Solve backup resource selection respecting budget, deadline, and availability."""
    obj = objective or OptimizationObjective()
    avail_budget = int(round(budget_inr if budget_inr is not None else state.remaining_emergency_budget()))
    max_time = int(
        round(
            max_activation_time_minutes
            if max_activation_time_minutes is not None
            else state.time_until_event_minutes
        )
    )
    target_node_id = state.root_cause or (next(iter(state.nodes.keys()), "outdoor_venue"))
    target_node = state.get_node(target_node_id)

    req_cap = required_capacity
    if req_cap is None:
        if target_node and target_node.required_capacity > 0:
            req_cap = target_node.required_capacity
        else:
            req_cap = float(state.expected_attendees)
    req_cap_int = max(0, int(round(req_cap)))

    candidates = [
        res
        for res in state.resources.values()
        if res.available
        and res.availability_status != "unavailable"
        and res.available_quantity > 0
        and (candidate_resource_ids is None or res.resource_id in candidate_resource_ids)
    ]

    if not candidates:
        return OptimizationSolution(
            status="infeasible",
            is_optimal=True,
            is_feasible=False,
            solver_backend="none",
            unresolved_demand=float(req_cap_int),
            notes=["No available backup resources found for optimization."],
        )

    ortools_result = _solve_with_ortools(candidates, req_cap_int, avail_budget, max_time, obj)
    if ortools_result is not None:
        selected, is_optimal, unresolved = ortools_result
        backend = "ortools_cp_sat"
    else:
        selected, is_optimal, unresolved = _solve_exact_fallback(
            candidates, req_cap_int, avail_budget, max_time, obj
        )
        backend = "exact_enumeration_fallback"

    allocated_cap = sum(r.capacity for r in selected)
    total_cost = sum(r.activation_cost_inr for r in selected)
    max_act_time = max((r.activation_time_minutes for r in selected), default=0.0)
    is_feasible = unresolved == 0 or (
        allow_split_sessions and allocated_cap > 0 and req_cap_int <= allocated_cap * 2
    )

    notes: list[str] = []
    if unresolved > 0:
        if allow_split_sessions and allocated_cap > 0 and req_cap_int <= allocated_cap * 2:
            notes.append(
                f"Single-pass capacity short by {unresolved}; feasible via 2 staggered sessions."
            )
        else:
            notes.append(
                f"Unresolved demand of {unresolved} remains within budget ({avail_budget} INR) and time ({max_time} min)."
            )

    actions = build_allocation_actions(
        selected_resources=selected,
        target_node_id=target_node_id,
        required_capacity=float(req_cap_int),
        allow_split_sessions=allow_split_sessions,
    )

    return OptimizationSolution(
        status="optimal" if is_optimal and is_feasible else ("feasible" if is_feasible else "infeasible"),
        is_optimal=is_optimal,
        is_feasible=is_feasible,
        solver_backend=backend,
        selected_resources=[r.resource_id for r in selected],
        allocated_capacity=allocated_cap,
        unresolved_demand=float(unresolved),
        total_cost_inr=total_cost,
        max_activation_time_minutes=max_act_time,
        actions=actions,
        notes=notes,
    )
