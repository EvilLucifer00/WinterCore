import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { StatusBadge } from "@/components/common/StatusBadge";

export function AffectedNodesList({ graph, simulation, currentStatuses = {} }) {
  if (!simulation || !graph) return null;

  const nodeLabel = Object.fromEntries((graph.nodes || []).map((n) => [n.id, n.label]));

  const sections = [
    {
      title: "Root Cause",
      ids: simulation.root_cause ? [simulation.root_cause] : [],
    },
    {
      title: "Direct Failures",
      ids: simulation.directly_affected || [],
    },
    {
      title: "Indirect Cascade",
      ids: simulation.indirectly_affected || [],
    },
  ];

  return (
    <Card>
      <CardHeader className="border-b border-border-main">
        <CardTitle className="text-sm">Affected Arrangements</CardTitle>
      </CardHeader>
      <CardContent className="space-y-3 pt-4 text-xs">
        {sections.map((sec) => (
          <div key={sec.title} className="space-y-1.5">
            <p className="font-semibold uppercase tracking-wider text-[10px] text-fg-secondary">
              {sec.title} ({sec.ids.length})
            </p>
            {sec.ids.length > 0 ? (
              <div className="space-y-1.5">
                {sec.ids.map((id) => (
                  <div
                    key={id}
                    className="flex items-center justify-between rounded-lg border border-border-main bg-surface px-2.5 py-2"
                  >
                    <span className="font-medium text-fg truncate">
                      {nodeLabel[id] || id}
                    </span>
                    <StatusBadge status={currentStatuses[id] || "healthy"} />
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-fg-muted">None</p>
            )}
          </div>
        ))}
      </CardContent>
    </Card>
  );
}
