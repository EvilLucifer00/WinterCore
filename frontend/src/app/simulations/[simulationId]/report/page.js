"use client";

import { Suspense, use, useState } from "react";
import { CheckCircle2, Download, Printer, ShieldAlert, XCircle } from "lucide-react";
import { toast } from "sonner";
import { DashboardLayout } from "@/layouts/DashboardLayout";
import { PageHeader } from "@/components/common/PageHeader";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { LoadingSpinner, ErrorState } from "@/components/common/States";
import { useReport } from "@/hooks/useRecovery";
import { formatCurrency } from "@/utils/formatCurrency";
import { formatDuration } from "@/utils/formatDuration";
import { downloadJson } from "@/utils/exportReport";

export default function ReportPage({ params }) {
  return (
    <Suspense
      fallback={
        <DashboardLayout>
          <LoadingSpinner label="Compiling preventive assessment report..." />
        </DashboardLayout>
      }
    >
      <ReportContent params={params} />
    </Suspense>
  );
}

function ReportContent({ params }) {
  const { simulationId } = use(params);
  const reportQuery = useReport(simulationId);
  const [checkedItems, setCheckedItems] = useState({});

  if (reportQuery.isLoading) {
    return (
      <DashboardLayout>
        <LoadingSpinner label="Compiling preventive assessment report..." />
      </DashboardLayout>
    );
  }

  if (reportQuery.isError) {
    return (
      <DashboardLayout>
        <ErrorState onRetry={reportQuery.refetch} />
      </DashboardLayout>
    );
  }

  const report = reportQuery.data;

  const toggleChecklist = (id) => {
    setCheckedItems((prev) => ({ ...prev, [id]: !prev[id] }));
  };

  return (
    <DashboardLayout>
      <PageHeader
        title="Preventive Assessment Report"
        description={`Actionable readiness blueprint for ${report?.event_summary?.name}`}
        actions={
          <div className="no-print flex flex-wrap gap-2.5">
            <Button
              variant="secondary"
              onClick={() => {
                downloadJson(report, `wintercore-report-${simulationId}.json`);
                toast.success("Downloaded JSON report");
              }}
            >
              <Download className="h-4 w-4" />
              Download JSON
            </Button>
            <Button
              onClick={() => {
                window.print();
              }}
            >
              <Printer className="h-4 w-4" />
              Print / Save PDF
            </Button>
          </div>
        }
      />

      {/* Event Summary & Impact */}
      <div className="grid gap-4 md:grid-cols-2">
        <Card className="print-card">
          <CardHeader className="border-b border-border-main">
            <CardTitle className="text-sm">Event Configuration Summary</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2.5 pt-4 text-xs">
            <div className="flex justify-between">
              <span className="print-muted text-fg-secondary">Event</span>
              <span className="font-semibold">{report.event_summary.name}</span>
            </div>
            <div className="flex justify-between">
              <span className="print-muted text-fg-secondary">Occasion / Location</span>
              <span className="font-medium">{report.event_summary.occasion} · {report.event_summary.location}</span>
            </div>
            <div className="flex justify-between">
              <span className="print-muted text-fg-secondary">Expected Attendees</span>
              <span className="font-semibold">{Number(report.event_summary.expected_attendees).toLocaleString("en-IN")}</span>
            </div>
            <div className="flex justify-between">
              <span className="print-muted text-fg-secondary">Total / Emergency Budget</span>
              <span className="font-semibold">
                {formatCurrency(report.event_summary.total_budget_inr)} /{" "}
                {formatCurrency(report.event_summary.emergency_budget_inr)}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="print-muted text-fg-secondary">Arrangements / Backups</span>
              <span className="font-semibold">
                {report.event_summary.arrangements_count} / {report.event_summary.backups_count}
              </span>
            </div>
          </CardContent>
        </Card>

        <Card className="print-card">
          <CardHeader className="border-b border-border-main">
            <CardTitle className="text-sm">Failure & Impact Assessment</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 pt-4 text-xs">
            <div>
              <p className="font-semibold text-sm">{report.failure_scenario.title}</p>
              <p className="print-muted mt-1 text-fg-secondary">{report.failure_scenario.root_cause}</p>
            </div>
            <div className="grid grid-cols-2 gap-3 pt-1">
              <div className="rounded-lg border border-red-500/35 bg-red-500/10 p-3">
                <span className="text-red-300">Before Recovery</span>
                <p className="mt-1 text-xl font-bold text-red-400">
                  {report.failure_scenario.impact_score_before}/100
                </p>
              </div>
              <div className="rounded-lg border border-emerald-500/35 bg-emerald-500/10 p-3">
                <span className="text-emerald-300">After Recovery</span>
                <p className="mt-1 text-xl font-bold text-emerald-400">
                  {report.failure_scenario.impact_score_after}/100
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Evaluated Strategies */}
      <Card className="print-card">
        <CardHeader className="border-b border-border-main">
          <CardTitle className="text-sm">Recovery Strategies Evaluated</CardTitle>
        </CardHeader>
        <CardContent className="divide-y divide-border-main p-0">
          {report.strategies_evaluated.map((strat) => {
            const ok = strat.status === "Recommended";
            return (
              <div key={strat.title} className="flex flex-col gap-2 p-4 text-xs sm:flex-row sm:items-center sm:justify-between">
                <div className="space-y-1">
                  <div className="flex items-center gap-2 font-semibold text-sm">
                    {ok ? (
                      <CheckCircle2 className="h-4 w-4 text-emerald-400" />
                    ) : (
                      <XCircle className="h-4 w-4 text-red-400" />
                    )}
                    <span>{strat.title}</span>
                  </div>
                  <p className="print-muted text-fg-secondary">{strat.reason}</p>
                </div>
                <div className="flex items-center gap-2.5 shrink-0">
                  <span className="font-mono font-semibold">{formatCurrency(strat.cost_inr)}</span>
                  <Badge tone={ok ? "healthy" : "failed"}>{strat.status}</Badge>
                </div>
              </div>
            );
          })}
        </CardContent>
      </Card>

      {/* Recommended Strategy & Remaining Vulnerabilities */}
      <div className="grid gap-4 md:grid-cols-2">
        <Card className="print-card border-emerald-500/40">
          <CardHeader className="border-b border-border-main">
            <CardTitle className="text-sm text-emerald-300">Recommended Recovery & Contingency Budget</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2.5 pt-4 text-xs">
            <p className="text-sm font-semibold">{report.recommended_strategy.title}</p>
            <div className="flex justify-between">
              <span className="print-muted text-fg-secondary">Required Contingency Budget</span>
              <span className="font-semibold text-emerald-400">
                {formatCurrency(report.recommended_strategy.required_contingency_budget_inr)}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="print-muted text-fg-secondary">Activation Time</span>
              <span className="font-semibold">
                {formatDuration(report.recommended_strategy.activation_time_minutes)}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="print-muted text-fg-secondary">Residual Schedule Delay</span>
              <span className="font-semibold">
                {formatDuration(report.recommended_strategy.residual_schedule_delay_minutes)}
              </span>
            </div>
          </CardContent>
        </Card>

        <Card className="print-card">
          <CardHeader className="border-b border-border-main">
            <CardTitle className="flex items-center gap-2 text-sm text-amber-300">
              <ShieldAlert className="h-4 w-4" />
              Remaining Vulnerabilities
            </CardTitle>
          </CardHeader>
          <CardContent className="pt-4">
            <ul className="list-disc space-y-2 pl-4 text-xs text-fg-secondary print-muted">
              {report.remaining_vulnerabilities.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          </CardContent>
        </Card>
      </div>

      {/* Preventive Checklist */}
      <Card className="print-card">
        <CardHeader className="border-b border-border-main">
          <CardTitle className="text-sm">Pre-Event Preventive Checklist</CardTitle>
        </CardHeader>
        <CardContent className="divide-y divide-border-main p-0">
          {report.preventive_checklist.map((item) => {
            const done = Boolean(checkedItems[item.id]);
            return (
              <label
                key={item.id}
                className="flex items-center justify-between gap-3 px-4 py-3 text-xs cursor-pointer hover:bg-surface/60"
              >
                <span className="flex items-center gap-3">
                  <input
                    type="checkbox"
                    checked={done}
                    onChange={() => toggleChecklist(item.id)}
                    className="h-4 w-4 accent-accent"
                  />
                  <span className={done ? "line-through text-fg-muted" : "font-medium"}>
                    {item.task}
                  </span>
                </span>
                <div className="flex items-center gap-2 shrink-0">
                  <span className="print-muted text-fg-secondary">{item.owner}</span>
                  <Badge
                    tone={
                      item.priority === "Critical"
                        ? "failed"
                        : item.priority === "High"
                        ? "warning"
                        : "default"
                    }
                  >
                    {item.priority}
                  </Badge>
                </div>
              </label>
            );
          })}
        </CardContent>
      </Card>
    </DashboardLayout>
  );
}
