"use client";

import { useState } from "react";
import Link from "next/link";
import { FileText, Play, Sparkles } from "lucide-react";
import { DashboardLayout } from "@/layouts/DashboardLayout";
import { PageHeader } from "@/components/common/PageHeader";
import { Card, CardContent } from "@/components/ui/card";
import { Select } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { LoadingSpinner, ErrorState } from "@/components/common/States";
import { useSimulationHistory } from "@/hooks/useSimulation";
import { ROUTES } from "@/constants/routes";
import { formatDate } from "@/utils/formatDate";

export default function HistoryPage() {
  const historyQuery = useSimulationHistory();
  const [severityFilter, setSeverityFilter] = useState("All");

  if (historyQuery.isLoading) {
    return (
      <DashboardLayout>
        <LoadingSpinner label="Loading simulation history..." />
      </DashboardLayout>
    );
  }

  if (historyQuery.isError) {
    return (
      <DashboardLayout>
        <ErrorState onRetry={historyQuery.refetch} />
      </DashboardLayout>
    );
  }

  const rows = (historyQuery.data || []).filter(
    (r) => severityFilter === "All" || r.severity === severityFilter
  );

  return (
    <DashboardLayout>
      <PageHeader
        title="Simulation History"
        description="Review past failure stress-tests, recovery validations, and archived preventive reports."
        actions={
          <Select
            aria-label="Filter history by severity"
            value={severityFilter}
            onChange={(e) => setSeverityFilter(e.target.value)}
            className="w-40 text-xs"
          >
            <option value="All">All Severities</option>
            <option value="Critical">Critical</option>
            <option value="High">High</option>
            <option value="Moderate">Moderate</option>
            <option value="Low">Low</option>
          </Select>
        }
      />

      <div className="space-y-3">
        {rows.map((item) => (
          <Card key={item.simulation_id}>
            <CardContent className="flex flex-col gap-4 p-5 sm:flex-row sm:items-center sm:justify-between">
              <div className="space-y-1">
                <div className="flex flex-wrap items-center gap-2">
                  <Badge tone={item.severity === "Critical" ? "failed" : "warning"}>
                    {item.severity}
                  </Badge>
                  <span className="font-mono text-xs text-fg-secondary">{item.simulation_id}</span>
                  <span className="text-xs text-fg-secondary">· {formatDate(item.executed_at)}</span>
                </div>
                <h3 className="text-base font-semibold text-fg">{item.scenario_label}</h3>
                <p className="text-xs text-fg-secondary">
                  {item.event_name} · Strategy:{" "}
                  <span className="text-fg">{item.recommended_strategy}</span>
                </p>
              </div>

              <div className="flex flex-wrap items-center gap-3">
                <div className="rounded-lg border border-border-main bg-surface px-3 py-1.5 font-mono text-xs">
                  <span className="text-red-400">{item.impact_score_before}</span>
                  <span className="mx-1.5 text-fg-muted">→</span>
                  <span className="text-emerald-400">{item.impact_score_after ?? "—"}</span>
                </div>
                <Link href={`${ROUTES.SIMULATE(item.event_id)}?sim=${item.simulation_id}`}>
                  <Button size="sm" variant="secondary">
                    <Play className="h-3.5 w-3.5" />
                    Simulate
                  </Button>
                </Link>
                <Link href={ROUTES.RECOVERY(item.simulation_id)}>
                  <Button size="sm" variant="ai">
                    <Sparkles className="h-3.5 w-3.5" />
                    Recovery
                  </Button>
                </Link>
                <Link href={ROUTES.REPORT(item.simulation_id)}>
                  <Button size="sm" variant="secondary">
                    <FileText className="h-3.5 w-3.5" />
                    Report
                  </Button>
                </Link>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>
    </DashboardLayout>
  );
}
