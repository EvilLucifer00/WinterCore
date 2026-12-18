import { describe, expect, it } from "vitest";
import { render } from "@testing-library/react";
import { DependencyGraph } from "@/features/graph/DependencyGraph";
import graphFixture from "@/mocks/graph.json";

describe("DependencyGraph rendering", () => {
  it("renders without infinite update loop", () => {
    const { container } = render(
      <DependencyGraph graph={graphFixture} mode="review" />
    );
    expect(container.querySelector(".react-flow")).toBeTruthy();
  });
});
