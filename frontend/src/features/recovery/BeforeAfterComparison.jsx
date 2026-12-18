"use client";

import { ArrowDownRight } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { ComparisonChart } from "@/components/charts/ComparisonChart";
import { formatCurrency } from "@/utils/formatCurrency";
import { formatDuration } from "@/utils/formatDuration";

export function BeforeAfterComparison({ comparison }) {
  if (!comparison?.before || !comparison?.after) return null;
  const { before, after } = comparison;

  const impactDrop = Math.round(
    ((before.impact_score - after.impact_score) / Math.max(1, before.impact_score)) * 100
  );

  const rows = [
    {
      label: "Impact score",
      before: `${before.impact_score}/100`,
      after: `${after.impact_score}/100`,
      beforePct: before.impact_score,
      afterPct: after.impact_score,
    },
    {
      label: "Affected attendees",
      before: Number(before.affected_attendees).toLocaleString("en-IN"),
      after: Number(after.affected_attendees).toLocaleString("en-IN"),
      beforePct: 100,
      afterPct: Math.round((after.affected_attendees / Math.max(1, before.affected_attendees)) * 100),
    },
    {
      label: "Disrupted arrangements",
      before: String(before.disrupted_arrangements),
      after: String(after.disrupted_arrangements),
      beforePct: 100,
      afterPct: Math.round((after.disrupted_arrangements / Math.max(1, before.disrupted_arrangements)) * 100),
    },
    {
      label: "Schedule delay",
      before: formatDuration(before.schedule_delay_minutes),
      after: formatDuration(after.schedule_delay_minutes),
      beforePct: 100,
      afterPct: Math.round((after.schedule_delay_minutes / Math.max(1, before.schedule_delay_minutes)) * 100),
    },
    {
      label: "Additional recovery cost",
      before: formatCurrency(before.recovery_cost_inr),
      after: formatCurrency(after.recovery_cost_inr),
      beforePct: 0,
      afterPct: 80,
    },
  ];

  return (
    <Card>
      <CardHeader className="border-b border-border-main flex-row flex-wrap items-center justify-between gap-2">
        <CardTitle className="text-base">Before vs. After AI Recovery</CardTitle>
        <Badge tone="healthy">
          <ArrowDownRight className="h-3.5 w-3.5" />
          -{impactDrop}% Disruption
        </Badge>
      </CardHeader>
      <CardContent className="grid gap-6 pt-5 lg:grid-cols-12">
        <div className="lg:col-span-6 space-y-3.5">
          {rows.map((row) => (
            <div
              key={row.label}
              className="rounded-lg border border-border-main bg-surface p-3 text-xs space-y-2"
            >
              <div className="flex items-center justify-between">
                <span className="font-medium text-fg">{row.label}</span>
                <div className="flex items-center gap-2 font-mono tabular-nums">
                  <span className="text-red-400">{row.before}</span>
                  <span className="text-fg-muted">→</span>
                  <span className="font-semibold text-emerald-400">{row.after}</span>
                </div>
              </div>
              <div className="grid grid-cols-2 gap-2">
                <div className="h-1.5 overflow-hidden rounded-full bg-card">
                  <div className="h-full bg-red-500" style={{ width: `${row.beforePct}%` }} />
                </div>
                <div className="h-1.5 overflow-hidden rounded-full bg-card">
                  <div className="h-full bg-emerald-500" style={{ width: `${row.afterPct}%` }} />
                </div>
              </div>
            </div>
          ))}
        </div>

        <div className="lg:col-span-6 flex flex-col justify-center rounded-xl border border-border-main bg-surface p-4">
          <p className="mb-3 text-xs font-semibold uppercase tracking-wider text-fg-secondary">
            Resilience Delta Chart
          </p>
          <ComparisonChart before={before} after={after} />
        </div>
      </CardContent>
    </Card>
  );
}
