import { CheckCircle2, Sparkles, XCircle } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";

export function AgentActivityPanel({ activity = [] }) {
  return (
    <Card>
      <CardHeader className="border-b border-border-main">
        <div className="flex items-center justify-between">
          <CardTitle className="flex items-center gap-2 text-sm">
            <Sparkles className="h-4 w-4 text-accent-ai" />
            AI Recovery Agent Tool Execution
          </CardTitle>
          <Badge tone="ai">{activity.length} steps</Badge>
        </div>
      </CardHeader>
      <CardContent className="divide-y divide-border-main p-0">
        {activity.map((item) => {
          const failed = item.status === "failed";
          return (
            <div key={item.step} className="flex items-start gap-3 px-4 py-3 text-xs">
              <span className="mt-0.5 shrink-0">
                {failed ? (
                  <XCircle className="h-4 w-4 text-red-400" />
                ) : (
                  <CheckCircle2 className="h-4 w-4 text-emerald-400" />
                )}
              </span>
              <div className="min-w-0 flex-1 space-y-1">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-semibold text-fg">
                    Step {item.step}: {item.label}
                  </span>
                  <div className="flex items-center gap-2">
                    <code className="rounded bg-surface px-1.5 py-0.5 font-mono text-[10px] text-accent-ai border border-border-main">
                      {item.tool}
                    </code>
                    <span className="font-mono text-[10px] text-fg-secondary">
                      {item.duration_ms}ms
                    </span>
                  </div>
                </div>
                <p className={cn("leading-relaxed", failed ? "text-red-300" : "text-fg-secondary")}>
                  {item.summary}
                </p>
              </div>
            </div>
          );
        })}
      </CardContent>
    </Card>
  );
}
