"use client";

import { Edit3, ShieldAlert, ShieldCheck } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { StatusBadge } from "@/components/common/StatusBadge";

export function NodeDetailsPanel({
  graph,
  selectedNodeId,
  nodeStatuses = {},
  editable = false,
  onEditDependencies,
}) {
  if (!graph) return null;
  const node = (graph.nodes || []).find((n) => n.id === selectedNodeId);

  if (!node) {
    return (
      <Card>
        <CardHeader className="border-b border-border-main">
          <CardTitle className="text-sm">Node Inspector</CardTitle>
        </CardHeader>
        <CardContent className="p-5 text-xs text-fg-secondary">
          Click any arrangement node in the dependency graph to inspect its status, upstream dependencies, downstream impact, and backup readiness.
        </CardContent>
      </Card>
    );
  }

  const labelById = Object.fromEntries((graph.nodes || []).map((n) => [n.id, n.label]));
  const dependsOn = (graph.edges || [])
    .filter((e) => e.target === node.id)
    .map((e) => labelById[e.source] || e.source);
  const affects = (graph.edges || [])
    .filter((e) => e.source === node.id)
    .map((e) => labelById[e.target] || e.target);

  const effectiveStatus = nodeStatuses[node.id] || node.status || "healthy";
  const backupInfo = node.attributes?.backup;

  return (
    <Card>
      <CardHeader className="border-b border-border-main">
        <div className="flex items-start justify-between gap-2">
          <div>
            <span className="text-[11px] uppercase tracking-wider text-fg-secondary">
              {node.type}
            </span>
            <CardTitle className="mt-0.5 text-base">{node.label}</CardTitle>
          </div>
          <StatusBadge status={effectiveStatus} />
        </div>
      </CardHeader>
      <CardContent className="space-y-4 pt-4 text-xs">
        <div className="grid grid-cols-2 gap-3 rounded-lg border border-border-main bg-surface p-3">
          <div>
            <span className="text-fg-secondary">Priority</span>
            <p className="mt-0.5 font-semibold capitalize text-fg">{node.priority}</p>
          </div>
          <div>
            <span className="text-fg-secondary">Backup</span>
            <p className="mt-0.5 flex items-center gap-1 font-semibold text-fg">
              {backupInfo ? (
                <>
                  <ShieldCheck className="h-3.5 w-3.5 text-emerald-400" />
                  Available
                </>
              ) : (
                <>
                  <ShieldAlert className="h-3.5 w-3.5 text-amber-400" />
                  Unavailable
                </>
              )}
            </p>
          </div>
        </div>

        {backupInfo ? (
          <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-2.5 text-emerald-200">
            Backup resource: <span className="font-medium">{String(backupInfo)}</span>
          </div>
        ) : null}

        <div className="space-y-1.5">
          <p className="font-semibold text-fg-secondary">Depends on ({dependsOn.length})</p>
          {dependsOn.length > 0 ? (
            <div className="flex flex-wrap gap-1.5">
              {dependsOn.map((d) => (
                <Badge key={d} tone="default">
                  {d}
                </Badge>
              ))}
            </div>
          ) : (
            <p className="text-fg-muted">Root node — no upstream dependencies</p>
          )}
        </div>

        <div className="space-y-1.5">
          <p className="font-semibold text-fg-secondary">Affects ({affects.length})</p>
          {affects.length > 0 ? (
            <div className="flex flex-wrap gap-1.5">
              {affects.map((a) => (
                <Badge key={a} tone="ice">
                  {a}
                </Badge>
              ))}
            </div>
          ) : (
            <p className="text-fg-muted">Terminal node — no downstream dependents</p>
          )}
        </div>

        {Object.keys(node.attributes || {}).length > 0 ? (
          <div className="space-y-1.5 border-t border-border-main pt-3">
            <p className="font-semibold text-fg-secondary">Attributes</p>
            <div className="space-y-1">
              {Object.entries(node.attributes)
                .filter(([k]) => k !== "backup")
                .map(([k, v]) => (
                  <div key={k} className="flex items-center justify-between">
                    <span className="text-fg-secondary">{k.replace(/_/g, " ")}</span>
                    <span className="font-mono text-fg">{String(v)}</span>
                  </div>
                ))}
            </div>
          </div>
        ) : null}

        {editable ? (
          <Button
            variant="secondary"
            size="sm"
            className="w-full"
            onClick={() => onEditDependencies?.(node.id)}
          >
            <Edit3 className="h-3.5 w-3.5" />
            Edit Dependencies
          </Button>
        ) : null}
      </CardContent>
    </Card>
  );
}
