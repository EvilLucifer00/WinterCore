import { MarkerType } from "@xyflow/react";

export function adaptGraph(
  graph,
  {
    nodeStatuses = {},
    affectedEdgeIds = [],
    recoveredNodeIds = [],
    selectedNodeId = null,
    categoryFilter = "all",
    mode = "review",
  } = {}
) {
  if (!graph) return { nodes: [], edges: [] };

  const affectedEdgeSet = new Set(affectedEdgeIds);
  const recoveredSet = new Set(recoveredNodeIds);

  const connectedNodeIds = new Set();
  if (selectedNodeId) {
    connectedNodeIds.add(selectedNodeId);
    (graph.edges || []).forEach((e) => {
      if (e.source === selectedNodeId) connectedNodeIds.add(e.target);
      if (e.target === selectedNodeId) connectedNodeIds.add(e.source);
    });
  }

  const nodes = (graph.nodes || []).map((node) => {
    const effectiveStatus = nodeStatuses[node.id] || node.status || "healthy";
    const matchesCategory =
      categoryFilter === "all" || node.type === categoryFilter;
    const dimmedBySelection =
      selectedNodeId && !connectedNodeIds.has(node.id);

    return {
      id: node.id,
      type: "arrangement",
      position: { x: 0, y: 0 },
      data: {
        label: node.label,
        status: effectiveStatus,
        priority: node.priority || "medium",
        attributes: node.attributes || {},
        arrangementType: node.type || "arrangement",
        isSelected: selectedNodeId === node.id,
        isRecovered: recoveredSet.has(node.id),
        dimmed: !matchesCategory || Boolean(dimmedBySelection),
        mode,
      },
    };
  });

  const edges = (graph.edges || []).map((edge) => {
    const isAffected = affectedEdgeSet.has(edge.id);
    const srcStatus = nodeStatuses[edge.source] || "healthy";
    const tgtStatus = nodeStatuses[edge.target] || "healthy";
    const isFailureFlow =
      mode === "simulation" &&
      (isAffected ||
        ["failed", "blocked", "degraded"].includes(srcStatus));
    const isRecoveryFlow =
      mode === "recovery" &&
      (recoveredSet.has(edge.source) || recoveredSet.has(edge.target));

    const stroke = isFailureFlow
      ? "#EF4444"
      : isRecoveryFlow
      ? "var(--accent)"
      : edge.required
      ? "var(--graph-edge-required)"
      : "var(--graph-edge-optional)";

    return {
      id: edge.id,
      source: edge.source,
      target: edge.target,
      type: "smoothstep",
      animated: isFailureFlow || isRecoveryFlow,
      style: {
        stroke,
        strokeWidth: isFailureFlow || isRecoveryFlow ? 2.5 : 1.5,
        strokeDasharray: edge.required ? undefined : "5 5",
        opacity:
          selectedNodeId &&
          edge.source !== selectedNodeId &&
          edge.target !== selectedNodeId
            ? 0.25
            : 1,
      },
      markerEnd: {
        type: MarkerType.ArrowClosed,
        color: stroke,
        width: 16,
        height: 16,
      },
      data: {
        dependencyType: edge.type,
        required: edge.required,
        isFailureFlow,
        isRecoveryFlow,
      },
    };
  });

  return { nodes, edges };
}
