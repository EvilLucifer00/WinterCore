"use client";

import { useMemo } from "react";
import { Select } from "@/components/ui/input";
import { cn } from "@/lib/utils";

export function ScenarioSelector({
  scenarios = [],
  selectedScenarioId,
  onSelectScenario,
}) {
  const grouped = useMemo(() => {
    const map = {};
    scenarios.forEach((s) => {
      const cat = s.category || "Other";
      if (!map[cat]) map[cat] = [];
      map[cat].push(s);
    });
    return map;
  }, [scenarios]);

  const active = scenarios.find((s) => s.id === selectedScenarioId);

  return (
    <div className="space-y-3">
      <div className="space-y-1.5">
        <label htmlFor="scenario-select" className="text-xs font-medium text-fg-secondary">
          Failure Scenario
        </label>
        <Select
          id="scenario-select"
          value={selectedScenarioId}
          onChange={(e) => {
            const sc = scenarios.find((s) => s.id === e.target.value);
            if (sc) onSelectScenario(sc);
          }}
        >
          {Object.entries(grouped).map(([category, items]) => (
            <optgroup key={category} label={category}>
              {items.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.label}
                </option>
              ))}
            </optgroup>
          ))}
        </Select>
      </div>

      {active ? (
        <div
          className={cn(
            "rounded-lg border border-border-main bg-surface p-2.5 text-xs text-fg-secondary"
          )}
        >
          <span className="font-semibold text-fg">{active.category}:</span>{" "}
          {active.description}
        </div>
      ) : null}
    </div>
  );
}
