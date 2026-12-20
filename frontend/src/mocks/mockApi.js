import templatesData from "@/mocks/templates.json";
import eventsData from "@/mocks/events.json";
import graphData from "@/mocks/graph.json";
import scenariosData from "@/mocks/scenarios.json";
import simulationData from "@/mocks/simulation.json";
import recoveryData from "@/mocks/recovery.json";
import batchSimulationData from "@/mocks/batchSimulation.json";
import reportData from "@/mocks/report.json";
import historyData from "@/mocks/history.json";

const delay = (ms = 220) => new Promise((resolve) => setTimeout(resolve, ms));

const clone = (val) => JSON.parse(JSON.stringify(val));
let simCounter = 0;

const PUBLIC_WORKSPACE = "__public__";
const WORKSPACE_STORAGE_KEY = "wintercore_workspace_id";

function currentWorkspaceId() {
  if (typeof window === "undefined") return null;
  try {
    return window.localStorage.getItem(WORKSPACE_STORAGE_KEY) || null;
  } catch {
    return null;
  }
}

function canReadMockEvent(ev) {
  const ws = currentWorkspaceId();
  if (!ws) return true;
  return ev?.owner_id === PUBLIC_WORKSPACE || ev?.owner_id === ws;
}

// In-memory store seeded with realistic hackathon fixtures
const db = {
  templates: clone(templatesData),
  events: new Map(
    clone(eventsData).map((e) => [e.id, { ...e, owner_id: PUBLIC_WORKSPACE }])
  ),
  graphs: new Map([["evt_001", clone(graphData)]]),
  simulations: new Map([["sim_001", clone(simulationData)]]),
  recoveries: new Map([["sim_001", clone(recoveryData)]]),
  reports: new Map([["sim_001", clone(reportData)]]),
  history: clone(historyData),
};

function buildGraphFromEvent(event) {
  if (event.id === "evt_001" && db.graphs.has("evt_001")) {
    return clone(db.graphs.get("evt_001"));
  }
  const arrangements = event.arrangements || [];
  const nodes = arrangements.map((arr) => ({
    id: arr.id,
    label: arr.name || arr.label || arr.id,
    type: arr.type || arr.category || "arrangement",
    status: "healthy",
    priority: arr.priority || "medium",
    attributes: arr.attributes || {},
  }));

  const nodeIds = new Set(nodes.map((n) => n.id));
  const edges = [];
  let edgeCounter = 1;

  arrangements.forEach((arr) => {
    const deps = arr.depends_on || [];
    deps.forEach((depId) => {
      if (nodeIds.has(depId) && depId !== arr.id) {
        edges.push({
          id: `edge_${String(edgeCounter++).padStart(3, "0")}`,
          source: depId,
          target: arr.id,
          type: "all_required",
          required: true,
        });
      }
    });
  });

  if (Array.isArray(event.dependencies)) {
    event.dependencies.forEach((dep) => {
      if (nodeIds.has(dep.source) && nodeIds.has(dep.target) && dep.source !== dep.target) {
        const exists = edges.some((e) => e.source === dep.source && e.target === dep.target);
        if (!exists) {
          edges.push({
            id: `edge_${String(edgeCounter++).padStart(3, "0")}`,
            source: dep.source,
            target: dep.target,
            type: dep.type || "all_required",
            required: dep.required ?? true,
          });
        }
      }
    });
  }

  return {
    event_id: event.id,
    nodes,
    edges,
  };
}

function validateGraphStructure(graph) {
  const errors = [];
  const warnings = [];
  const nodeIds = new Set(graph.nodes.map((n) => n.id));

  // Self loops or missing nodes
  for (const edge of graph.edges) {
    if (edge.source === edge.target) {
      errors.push(`Self-dependency detected on "${edge.source}".`);
    }
    if (!nodeIds.has(edge.source) || !nodeIds.has(edge.target)) {
      errors.push(`Edge "${edge.id}" references an unknown node.`);
    }
  }

  // Cycle detection via DFS
  const adj = new Map();
  graph.nodes.forEach((n) => adj.set(n.id, []));
  graph.edges.forEach((e) => {
    if (adj.has(e.source)) adj.get(e.source).push(e.target);
  });

  const state = new Map(); // 0 = unvisited, 1 = visiting, 2 = visited
  const hasCycle = (nodeId) => {
    state.set(nodeId, 1);
    for (const nxt of adj.get(nodeId) || []) {
      if (state.get(nxt) === 1) return true;
      if (!state.get(nxt) && hasCycle(nxt)) return true;
    }
    state.set(nodeId, 2);
    return false;
  };

  for (const node of graph.nodes) {
    if (!state.get(node.id) && hasCycle(node.id)) {
      errors.push("Circular dependency detected in graph. Remove cycles before confirming.");
      break;
    }
  }

  // Check isolated critical nodes
  const connected = new Set();
  graph.edges.forEach((e) => {
    connected.add(e.source);
    connected.add(e.target);
  });
  graph.nodes.forEach((n) => {
    if (!connected.has(n.id)) {
      warnings.push(`"${n.label}" has no incoming or outgoing dependencies.`);
    }
  });

  return {
    valid: errors.length === 0,
    errors,
    warnings,
  };
}

function runGraphCascade(graph, event, scenarioPayload) {
  const targetId = scenarioPayload.target_node || graph.nodes[0]?.id;
  const severity = Number(scenarioPayload.severity ?? 90);
  const scenarioType = scenarioPayload.type || "venue_unavailable";

  // Return flagship fixture if running the default demo scenario on evt_001
  if (
    event?.id === "evt_001" &&
    scenarioType === "venue_unavailable" &&
    targetId === "outdoor_venue"
  ) {
    const sim = clone(simulationData);
    sim.scenario.severity = severity;
    db.simulations.set(sim.simulation_id, sim);
    return sim;
  }

  const adj = new Map();
  const edgeMap = new Map();
  graph.nodes.forEach((n) => adj.set(n.id, []));
  graph.edges.forEach((e) => {
    if (adj.has(e.source)) adj.get(e.source).push(e);
    edgeMap.set(e.id, e);
  });

  const nodeById = new Map(graph.nodes.map((n) => [n.id, n]));
  const nodeStatuses = {};
  graph.nodes.forEach((n) => {
    nodeStatuses[n.id] = "healthy";
  });

  const directlyAffected = [];
  const indirectlyAffected = [];
  const affectedEdgeIds = [];
  const failurePaths = [];
  const logs = [];
  let step = 1;

  const targetNode = nodeById.get(targetId);
  nodeStatuses[targetId] = severity >= 60 ? "failed" : "degraded";
  logs.push({
    step: step++,
    timestamp: "19:00:02",
    phase: "root",
    node_id: targetId,
    status: nodeStatuses[targetId],
    edge_ids: [],
    message: `${targetNode?.label || targetId} experienced ${scenarioType.replace(/_/g, " ")} (severity ${severity}%)`,
  });

  const queue = [{ id: targetId, depth: 0, path: [targetId] }];
  const visited = new Set([targetId]);

  while (queue.length > 0) {
    const current = queue.shift();
    const outEdges = adj.get(current.id) || [];

    for (const edge of outEdges) {
      affectedEdgeIds.push(edge.id);
      if (!visited.has(edge.target)) {
        visited.add(edge.target);
        const nextDepth = current.depth + 1;
        const targetObj = nodeById.get(edge.target);
        const nextStatus = edge.required
          ? nextDepth === 1
            ? "blocked"
            : "blocked"
          : "degraded";

        nodeStatuses[edge.target] = nextStatus;
        if (nextDepth === 1) directlyAffected.push(edge.target);
        else indirectlyAffected.push(edge.target);

        const nextPath = [...current.path, edge.target];
        failurePaths.push(nextPath);

        logs.push({
          step: step++,
          timestamp: `19:00:${String(Math.min(58, step * 4)).padStart(2, "0")}`,
          phase: nextDepth === 1 ? "direct" : "indirect",
          node_id: edge.target,
          status: nextStatus,
          edge_ids: [edge.id],
          message: `${targetObj?.label || edge.target} ${nextStatus} via ${edge.type.replace(/_/g, " ")} dependency`,
        });

        queue.push({ id: edge.target, depth: nextDepth, path: nextPath });
      }
    }
  }

  const totalAffected = 1 + directlyAffected.length + indirectlyAffected.length;
  const rawScore = Math.min(98, Math.round((totalAffected / Math.max(1, graph.nodes.length)) * 85 + severity * 0.25));
  const impactScore = Math.max(18, rawScore);
  const severityLabel =
    impactScore >= 75 ? "Critical" : impactScore >= 50 ? "High" : impactScore >= 25 ? "Moderate" : "Low";

  logs.push({
    step: step++,
    timestamp: "19:00:45",
    phase: "summary",
    node_id: null,
    status: null,
    edge_ids: [],
    message: `Impact assessment completed — Score ${impactScore}/100 (${severityLabel}), ${totalAffected} nodes affected`,
  });

  const simId = `sim_${Date.now().toString(36)}_${++simCounter}`;
  const attendees = event?.expected_attendees || 5000;
  const simResult = {
    simulation_id: simId,
    event_id: graph.event_id,
    status: "completed",
    scenario: {
      type: scenarioType,
      label: scenarioType.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase()),
      target_node: targetId,
      severity,
      cause: scenarioPayload.cause || `Simulated ${scenarioType.replace(/_/g, " ")} on ${targetNode?.label || targetId}.`,
    },
    root_cause: targetId,
    directly_affected: directlyAffected,
    indirectly_affected: indirectlyAffected,
    affected_edge_ids: affectedEdgeIds,
    node_statuses: nodeStatuses,
    failure_paths: failurePaths.length ? failurePaths : [[targetId]],
    impact_score: impactScore,
    severity_label: severityLabel,
    affected_attendees: Math.round((attendees * Math.min(100, impactScore + 8)) / 100),
    schedule_delay_minutes: Math.round(impactScore * 1.25),
    available_budget_inr: event?.emergency_budget_inr ?? 100000,
    available_resources: (event?.resources || []).map((r) => r.name),
    resource_shortages: [
      {
        resource: `${targetNode?.label || targetId} Continuity`,
        required: 100,
        available: Math.max(0, 100 - severity),
        unit: "%",
      },
    ],
    snapshot_id: `snap_${simId}`,
    created_at: new Date().toISOString(),
    logs,
  };

  db.simulations.set(simId, simResult);
  return clone(simResult);
}

export const mockApi = {
  // Templates
  getTemplates: async () => {
    await delay(150);
    return clone(db.templates);
  },
  getTemplateByOccasion: async (occasion) => {
    await delay(150);
    return clone(db.templates.find((t) => t.id === occasion) || db.templates[0]);
  },
  getTemplateScenarios: async () => {
    await delay(140);
    return clone(scenariosData);
  },

  // Events
  listEvents: async () => {
    await delay(150);
    return Array.from(db.events.values()).filter(canReadMockEvent).map(clone);
  },
  getEvent: async (eventId) => {
    await delay(140);
    const event = db.events.get(eventId) || db.events.get("evt_001");
    return clone(event);
  },
  createEvent: async (payload) => {
    await delay(250);
    const id = payload.id || `evt_${Date.now().toString(36)}`;
    const event = {
      ...payload,
      id,
      owner_id: currentWorkspaceId() || PUBLIC_WORKSPACE,
      status: "draft",
      created_at: new Date().toISOString(),
    };
    db.events.set(id, event);
    return clone(event);
  },
  updateEvent: async (eventId, payload) => {
    await delay(180);
    const existing = db.events.get(eventId);
    if (!existing) throw new Error(`Event ${eventId} not found`);
    const updated = { ...existing, ...payload };
    db.events.set(eventId, updated);
    return clone(updated);
  },
  deleteEvent: async (eventId) => {
    await delay(150);
    db.events.delete(eventId);
    db.graphs.delete(eventId);
    return { deleted: true, id: eventId };
  },

  // Graph
  generateGraph: async (eventId) => {
    await delay(280);
    const event = db.events.get(eventId) || db.events.get("evt_001");
    const graph = buildGraphFromEvent(event);
    db.graphs.set(event.id, graph);
    return clone(graph);
  },
  getGraph: async (eventId) => {
    await delay(160);
    if (db.graphs.has(eventId)) return clone(db.graphs.get(eventId));
    const event = db.events.get(eventId) || db.events.get("evt_001");
    const graph = buildGraphFromEvent(event);
    db.graphs.set(eventId, graph);
    return clone(graph);
  },
  updateGraph: async (eventId, graphPayload) => {
    await delay(200);
    const updated = { ...graphPayload, event_id: eventId };
    db.graphs.set(eventId, updated);
    return clone(updated);
  },
  validateGraph: async (eventId, graphPayload) => {
    await delay(180);
    const graph = graphPayload || db.graphs.get(eventId) || clone(graphData);
    return validateGraphStructure(graph);
  },

  // Scenarios & Simulation
  getScenarios: async () => {
    await delay(150);
    return clone(scenariosData);
  },
  runSimulation: async (payload) => {
    await delay(320);
    const event = db.events.get(payload.event_id) || db.events.get("evt_001");
    const graph = db.graphs.get(payload.event_id) || buildGraphFromEvent(event);
    return runGraphCascade(graph, event, payload.scenario);
  },
  runBatchSimulation: async (eventId) => {
    await delay(420);
    const event = db.events.get(eventId) || db.events.get("evt_001");
    if (event.id === "evt_001") {
      return clone(batchSimulationData);
    }
    const graph = db.graphs.get(eventId) || buildGraphFromEvent(event);
    const results = scenariosData.slice(0, 6).map((sc, idx) => {
      const target = graph.nodes[idx % Math.max(1, graph.nodes.length)]?.id || "outdoor_venue";
      const sim = runGraphCascade(graph, event, {
        type: sc.id,
        target_node: target,
        severity: sc.default_severity,
      });
      return {
        rank: idx + 1,
        simulation_id: sim.simulation_id,
        scenario_type: sc.id,
        scenario_label: sc.label,
        category: sc.category,
        target_node: target,
        impact_score: sim.impact_score,
        severity: sim.severity_label,
        affected_nodes: 1 + sim.directly_affected.length + sim.indirectly_affected.length,
        affected_attendees: sim.affected_attendees,
        schedule_delay_minutes: sim.schedule_delay_minutes,
      };
    });
    results.sort((a, b) => b.impact_score - a.impact_score);
    results.forEach((r, i) => {
      r.rank = i + 1;
    });
    return {
      event_id: eventId,
      executed_at: new Date().toISOString(),
      total_scenarios: results.length,
      critical_dependencies: graph.nodes.slice(0, 4).map((n) => ({
        node_id: n.id,
        label: n.label,
        dependent_count: graph.edges.filter((e) => e.source === n.id).length,
        avg_impact: 72,
      })),
      results,
    };
  },
  getSimulation: async (simulationId) => {
    await delay(140);
    const sim = db.simulations.get(simulationId) || db.simulations.get("sim_001");
    return clone(sim);
  },
  getSimulationLogs: async (simulationId) => {
    await delay(120);
    const sim = db.simulations.get(simulationId) || db.simulations.get("sim_001");
    return clone(sim.logs || []);
  },
  listHistory: async () => {
    await delay(150);
    const extras = Array.from(db.simulations.values())
      .filter((s) => !db.history.some((h) => h.simulation_id === s.simulation_id))
      .map((s) => ({
        simulation_id: s.simulation_id,
        event_id: s.event_id,
        event_name: db.events.get(s.event_id)?.name || "Configured Event",
        scenario_label: s.scenario?.label || s.scenario?.type,
        severity: s.severity_label,
        impact_score_before: s.impact_score,
        impact_score_after: db.recoveries.get(s.simulation_id)?.comparison?.after?.impact_score ?? null,
        recovery_status: db.recoveries.has(s.simulation_id) ? "Validated" : "Pending",
        recommended_strategy:
          db.recoveries.get(s.simulation_id)?.candidates?.find((c) => c.is_feasible)?.title || "Not generated",
        executed_at: s.created_at,
      }));
    return [...extras, ...clone(db.history)].filter((item) => {
      const ev = db.events.get(item.event_id);
      return !ev || canReadMockEvent(ev);
    });
  },
  listEventHistory: async (eventId) => {
    const all = await mockApi.listHistory();
    return all.filter((item) => item.event_id === eventId);
  },

  // AI Recovery
  generateRecovery: async (simulationId) => {
    await delay(480);
    if (db.recoveries.has(simulationId)) {
      return clone(db.recoveries.get(simulationId));
    }
    const sim = db.simulations.get(simulationId) || db.simulations.get("sim_001");
    const rec = clone(recoveryData);
    rec.simulation_id = simulationId;
    rec.event_id = sim.event_id;
    rec.comparison.before.impact_score = sim.impact_score;
    rec.comparison.before.affected_attendees = sim.affected_attendees;
    rec.comparison.before.disrupted_arrangements =
      1 + sim.directly_affected.length + sim.indirectly_affected.length;
    rec.comparison.before.schedule_delay_minutes = sim.schedule_delay_minutes;
    rec.comparison.after.impact_score = Math.max(12, Math.round(sim.impact_score * 0.34));
    rec.comparison.after.affected_attendees = Math.round(sim.affected_attendees * 0.2);
    rec.comparison.after.schedule_delay_minutes = Math.round(sim.schedule_delay_minutes * 0.25);

    const recoveredGraphState = {};
    Object.entries(sim.node_statuses || {}).forEach(([nodeId, st]) => {
      if (st === "failed") recoveredGraphState[nodeId] = "recovering";
      else if (st === "blocked") recoveredGraphState[nodeId] = "healthy";
      else recoveredGraphState[nodeId] = st;
    });
    rec.recovered_graph_state = recoveredGraphState;
    rec.activated_backup_nodes = [sim.root_cause, ...(sim.directly_affected || []).slice(0, 2)];

    db.recoveries.set(simulationId, rec);
    return clone(rec);
  },
  replayRecovery: async (simulationId) => {
    await delay(220);
    const rec = db.recoveries.get(simulationId) || (await mockApi.generateRecovery(simulationId));
    return clone(rec);
  },
  validatePlan: async () => {
    await delay(160);
    return {
      is_feasible: true,
      violations: [],
      estimated_cost_inr: 80000,
      activation_time_minutes: 60,
      warnings: [],
    };
  },
  optimizeRecovery: async (simulationId) => {
    await delay(260);
    const rec = db.recoveries.get(simulationId) || (await mockApi.generateRecovery(simulationId));
    const best = rec.candidates?.find((c) => c.is_feasible) || rec.candidates?.[0];
    return {
      status: "optimal",
      is_optimal: true,
      is_feasible: Boolean(best?.is_feasible),
      solver_backend: "mock",
      selected_resources: best?.required_resources || [],
      allocated_capacity: 5000,
      unresolved_demand: 0,
      total_cost_inr: best?.estimated_cost_inr || 0,
      max_activation_time_minutes: best?.activation_time_minutes || 0,
      actions: best?.actions || [],
      notes: ["Mock optimization response"],
    };
  },
  getComparison: async (simulationId) => {
    await delay(140);
    const rec = db.recoveries.get(simulationId) || (await mockApi.generateRecovery(simulationId));
    return clone(rec.comparison);
  },

  // Preventive Report
  getReport: async (simulationId) => {
    await delay(200);
    if (db.reports.has(simulationId)) {
      return clone(db.reports.get(simulationId));
    }
    const sim = db.simulations.get(simulationId) || db.simulations.get("sim_001");
    const rec = db.recoveries.get(simulationId) || (await mockApi.generateRecovery(simulationId));
    const event = db.events.get(sim.event_id) || db.events.get("evt_001");
    const rep = clone(reportData);
    rep.report_id = `rep_${simulationId}`;
    rep.simulation_id = simulationId;
    rep.event_id = sim.event_id;
    rep.generated_at = new Date().toISOString();
    rep.event_summary = {
      name: event.name,
      occasion: event.occasion,
      location: event.location,
      expected_attendees: event.expected_attendees,
      total_budget_inr: event.budget_inr,
      emergency_budget_inr: event.emergency_budget_inr,
      arrangements_count: event.arrangements?.length || 0,
      backups_count: event.resources?.length || 0,
    };
    rep.failure_scenario = {
      title: sim.scenario?.label || "Simulated Failure",
      root_cause: sim.scenario?.cause || sim.root_cause,
      direct_dependencies: sim.directly_affected,
      indirect_dependencies: sim.indirectly_affected,
      impact_score_before: rec.comparison.before.impact_score,
      impact_score_after: rec.comparison.after.impact_score,
    };
    db.reports.set(simulationId, rep);
    return clone(rep);
  },
};
