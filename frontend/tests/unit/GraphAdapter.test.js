import { describe, expect, it } from "vitest";
import { adaptGraph } from "@/features/graph/utils/graphAdapter";
import { layoutGraph } from "@/features/graph/utils/graphLayout";
import graphFixture from "@/mocks/graph.json";

describe("graphAdapter & graphLayout", () => {
  it("converts backend graph nodes and edges into React Flow structures", () => {
    const { nodes, edges } = adaptGraph(graphFixture, {
      nodeStatuses: { outdoor_venue: "failed", stage_setup: "blocked" },
      affectedEdgeIds: ["edge_001"],
      mode: "simulation",
    });

    expect(nodes).toHaveLength(graphFixture.nodes.length);
    expect(edges).toHaveLength(graphFixture.edges.length);

    const outdoor = nodes.find((n) => n.id === "outdoor_venue");
    expect(outdoor.type).toBe("arrangement");
    expect(outdoor.data.status).toBe("failed");

    const edge1 = edges.find((e) => e.id === "edge_001");
    expect(edge1.animated).toBe(true);
    expect(edge1.style.stroke).toBe("#EF4444");
  });

  it("computes finite Dagre layout positions for all nodes", () => {
    const { nodes, edges } = adaptGraph(graphFixture);
    const laidOut = layoutGraph(nodes, edges);

    laidOut.nodes.forEach((n) => {
      expect(Number.isFinite(n.position.x)).toBe(true);
      expect(Number.isFinite(n.position.y)).toBe(true);
    });
  });
});
