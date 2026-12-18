"use client";

import { useState } from "react";
import { Loader2, Play, RotateCcw, ShieldAlert, Sparkles } from "lucide-react";
import { Input, Select } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { SCENARIO_FAILURE_FIELDS } from "@/constants/scenarioTypes";

export function FailureConfigForm({
  scenarioId,
  nodes = [],
  targetNodeId,
  severity,
  onTargetNodeChange,
  onSeverityChange,
  onRunSimulation,
  onRunAllScenarios,
  onResetSimulation,
  onReplaySimulation,
  onGenerateRecovery,
  isRunning,
  hasSimulationResult,
}) {
  const [extraParams, setExtraParams] = useState({});
  const fields = SCENARIO_FAILURE_FIELDS[scenarioId] || SCENARIO_FAILURE_FIELDS.venue_unavailable;

  return (
    <div className="space-y-4">
      {fields.map((field) => {
        if (field.type === "node_select") {
          return (
            <div key={field.name} className="space-y-1.5">
              <label htmlFor="sim-target-node" className="text-xs font-medium text-fg-secondary">
                {field.label}
              </label>
              <Select
                id="sim-target-node"
                value={targetNodeId}
                onChange={(e) => onTargetNodeChange(e.target.value)}
              >
                {nodes.map((node) => (
                  <option key={node.id} value={node.id}>
                    {node.label}
                  </option>
                ))}
              </Select>
            </div>
          );
        }

        return (
          <div key={field.name} className="space-y-1.5">
            <label htmlFor={`extra-${field.name}`} className="text-xs font-medium text-fg-secondary">
              {field.label}
            </label>
            <Input
              id={`extra-${field.name}`}
              type="number"
              min={field.min ?? 0}
              max={field.max}
              value={extraParams[field.name] ?? field.defaultValue ?? 0}
              onChange={(e) =>
                setExtraParams((prev) => ({
                  ...prev,
                  [field.name]: Number(e.target.value) || 0,
                }))
              }
            />
          </div>
        );
      })}

      <div className="space-y-1.5">
        <div className="flex items-center justify-between text-xs">
          <label htmlFor="sim-severity" className="font-medium text-fg-secondary">
            Failure Severity
          </label>
          <span className="font-mono font-semibold text-fg">{severity}%</span>
        </div>
        <input
          id="sim-severity"
          type="range"
          min={10}
          max={100}
          step={5}
          value={severity}
          onChange={(e) => onSeverityChange(Number(e.target.value))}
          className="w-full accent-accent cursor-pointer"
        />
      </div>

      <div className="space-y-2 pt-2">
        <Button
          className="w-full"
          disabled={isRunning || !targetNodeId}
          onClick={() => onRunSimulation(extraParams)}
        >
          {isRunning ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin" />
              Simulating Cascade...
            </>
          ) : (
            <>
              <Play className="h-4 w-4" />
              Run Simulation
            </>
          )}
        </Button>

        <div className="grid grid-cols-2 gap-2">
          <Button
            variant="secondary"
            size="sm"
            disabled={isRunning || !hasSimulationResult}
            onClick={onReplaySimulation}
          >
            <Play className="h-3.5 w-3.5" />
            Replay
          </Button>
          <Button
            variant="secondary"
            size="sm"
            disabled={isRunning || !hasSimulationResult}
            onClick={onResetSimulation}
          >
            <RotateCcw className="h-3.5 w-3.5" />
            Reset
          </Button>
        </div>

        <Button
          variant="secondary"
          size="sm"
          className="w-full"
          disabled={isRunning}
          onClick={onRunAllScenarios}
        >
          <ShieldAlert className="h-3.5 w-3.5 text-amber-400" />
          Run All Scenarios
        </Button>

        <Button
          variant="ai"
          className="w-full"
          disabled={isRunning || !hasSimulationResult}
          onClick={onGenerateRecovery}
        >
          <Sparkles className="h-4 w-4" />
          Generate AI Recovery Plan
        </Button>
      </div>
    </div>
  );
}
