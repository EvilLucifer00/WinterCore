import dagre from "@dagrejs/dagre";

const NODE_WIDTH = 210;
const NODE_HEIGHT = 92;

export function layoutGraph(nodes, edges, direction = "TB") {
  if (!nodes || nodes.length === 0) return { nodes: [], edges: edges || [] };

  const graph = new dagre.graphlib.Graph({
    multigraph: true,
  });

  graph.setDefaultEdgeLabel(() => ({}));
  graph.setGraph({
    rankdir: direction,
    nodesep: 32,
    ranksep: 72,
  });

  nodes.forEach((node) => {
    graph.setNode(node.id, {
      width: NODE_WIDTH,
      height: NODE_HEIGHT,
    });
  });

  (edges || []).forEach((edge) => {
    graph.setEdge(edge.source, edge.target, {}, edge.id);
  });

  dagre.layout(graph);

  return {
    nodes: nodes.map((node) => {
      const pos = graph.node(node.id);
      return {
        ...node,
        position: {
          x: (pos?.x ?? 0) - NODE_WIDTH / 2,
          y: (pos?.y ?? 0) - NODE_HEIGHT / 2,
        },
      };
    }),
    edges,
  };
}
