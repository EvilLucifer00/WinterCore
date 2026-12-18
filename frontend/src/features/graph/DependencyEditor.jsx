"use client";

import { useState } from "react";
import { Check, Loader2 } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Select } from "@/components/ui/input";
import { Button } from "@/components/ui/button";

const DEPENDENCY_CONDITIONS = [
  { value: "all_required", label: "All required", required: true },
  { value: "any_alternative", label: "Any available alternative", required: false },
  { value: "minimum_capacity", label: "Minimum capacity", required: true },
  { value: "optional", label: "Optional dependency", required: false },
];

export function DependencyEditor({
  graph,
  targetNodeId,
  isSaving,
  onSaveDraft,
  onCancel,
}) {
  const targetNode = (graph?.nodes || []).find((n) => n.id === targetNodeId);
  const existingIncoming = (graph?.edges || []).filter((e) => e.target === targetNodeId);

  const [selectedSources, setSelectedSources] = useState(
    () => new Set(existingIncoming.map((e) => e.source))
  );
  const [condition, setCondition] = useState(
    existingIncoming[0]?.type || "all_required"
  );

  if (!targetNode) return null;

  const candidates = (graph?.nodes || []).filter((n) => n.id !== targetNodeId);

  const toggleSource = (sourceId) => {
    setSelectedSources((prev) => {
      const next = new Set(prev);
      if (next.has(sourceId)) next.delete(sourceId);
      else next.add(sourceId);
      return next;
    });
  };

  const handleSave = () => {
    const condObj =
      DEPENDENCY_CONDITIONS.find((c) => c.value === condition) || DEPENDENCY_CONDITIONS[0];

    const keptEdges = (graph.edges || []).filter((e) => e.target !== targetNodeId);
    const newEdges = Array.from(selectedSources).map((sourceId, idx) => {
      const existing = existingIncoming.find((e) => e.source === sourceId);
      return {
        id: existing?.id || `edge_${targetNodeId}_${sourceId}_${idx}`,
        source: sourceId,
        target: targetNodeId,
        type: condObj.value,
        required: condObj.required,
      };
    });

    onSaveDraft({
      ...graph,
      edges: [...keptEdges, ...newEdges],
    });
  };

  return (
    <Card className="border-accent/50">
      <CardHeader className="border-b border-border-main">
        <CardTitle className="text-sm">
          Edit Dependencies: {targetNode.label}
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-4 pt-4 text-xs">
        <div className="space-y-1.5">
          <label htmlFor="dep-condition" className="font-medium text-fg-secondary">
            Dependency condition
          </label>
          <Select
            id="dep-condition"
            value={condition}
            onChange={(e) => setCondition(e.target.value)}
          >
            {DEPENDENCY_CONDITIONS.map((c) => (
              <option key={c.value} value={c.value}>
                {c.label}
              </option>
            ))}
          </Select>
        </div>

        <div className="space-y-1.5">
          <p className="font-medium text-fg-secondary">
            {targetNode.label} depends on:
          </p>
          <div className="max-h-56 space-y-1 overflow-y-auto rounded-lg border border-border-main bg-surface p-2">
            {candidates.map((cand) => {
              const checked = selectedSources.has(cand.id);
              return (
                <label
                  key={cand.id}
                  className="flex items-center justify-between rounded-md px-2.5 py-1.5 hover:bg-card cursor-pointer"
                >
                  <span className="flex items-center gap-2 text-fg">
                    <input
                      type="checkbox"
                      checked={checked}
                      onChange={() => toggleSource(cand.id)}
                      className="h-3.5 w-3.5 accent-accent"
                    />
                    {cand.label}
                  </span>
                  <span className="text-[10px] uppercase text-fg-muted">{cand.type}</span>
                </label>
              );
            })}
          </div>
        </div>

        <div className="flex items-center justify-end gap-2">
          <Button size="sm" variant="secondary" onClick={onCancel} disabled={isSaving}>
            Cancel
          </Button>
          <Button size="sm" onClick={handleSave} disabled={isSaving}>
            {isSaving ? (
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
            ) : (
              <Check className="h-3.5 w-3.5" />
            )}
            Apply & Validate
          </Button>
        </div>
      </CardContent>
    </Card>
  );
}
