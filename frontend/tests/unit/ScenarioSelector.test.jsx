import { describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";
import { ScenarioSelector } from "@/features/simulation/ScenarioSelector";
import scenariosFixture from "@/mocks/scenarios.json";

describe("ScenarioSelector", () => {
  it("renders grouped scenarios and triggers selection callback", () => {
    const onSelect = vi.fn();
    render(
      <ScenarioSelector
        scenarios={scenariosFixture}
        selectedScenarioId="venue_unavailable"
        onSelectScenario={onSelect}
      />
    );

    const select = screen.getByLabelText(/Failure Scenario/i);
    fireEvent.change(select, { target: { value: "power_failure" } });
    expect(onSelect).toHaveBeenCalledTimes(1);
    expect(onSelect.mock.calls[0][0].id).toBe("power_failure");
  });
});
