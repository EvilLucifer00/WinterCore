"use client";

import { AlertTriangle, CheckCircle2, GitBranch, Loader2, ShieldCheck } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { BudgetSummary } from "./BudgetSummary";
import { formatDate } from "@/utils/formatDate";
import { formatCurrency } from "@/utils/formatCurrency";

export function EventSummary({
  eventDetails,
  arrangementsConfig,
  isSubmitting,
  onBack,
  onGenerateGraph,
}) {
  const selected = Object.values(arrangementsConfig).filter((a) => a.selected);
  const backups = selected.filter((a) => a.backup?.backup_available);

  const selectedIds = new Set(selected.map((a) => a.id));
  const dependencyWarnings = [];
  selected.forEach((a) => {
    (a.depends_on || []).forEach((dep) => {
      if (!selectedIds.has(dep)) {
        dependencyWarnings.push(
          `"${a.label}" depends on "${dep}", which is currently unchecked.`
        );
      }
    });
  });

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-semibold text-fg">Review Event Configuration</h2>
        <p className="mt-1 text-sm text-fg-secondary">
          Confirm your arrangements and backups, then generate the interactive dependency graph.
        </p>
      </div>

      <div className="grid gap-5 lg:grid-cols-12">
        <div className="lg:col-span-8 space-y-5">
          <Card>
            <CardHeader className="border-b border-border-main">
              <CardTitle className="text-base">{eventDetails.name}</CardTitle>
            </CardHeader>
            <CardContent className="grid gap-3 pt-4 text-sm sm:grid-cols-2">
              <div>
                <span className="text-xs text-fg-secondary">Occasion</span>
                <p className="font-medium capitalize text-fg">{eventDetails.occasion}</p>
              </div>
              <div>
                <span className="text-xs text-fg-secondary">Location</span>
                <p className="font-medium text-fg">{eventDetails.location}</p>
              </div>
              <div>
                <span className="text-xs text-fg-secondary">Start Time</span>
                <p className="font-medium text-fg">
                  {formatDate(eventDetails.start_datetime)}
                </p>
              </div>
              <div>
                <span className="text-xs text-fg-secondary">Attendees & Volunteers</span>
                <p className="font-medium text-fg">
                  {Number(eventDetails.expected_attendees).toLocaleString("en-IN")} guests ·{" "}
                  {eventDetails.available_volunteers} volunteers
                </p>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="border-b border-border-main">
              <CardTitle className="text-sm">
                Selected Arrangements ({selected.length}) & Backups ({backups.length})
              </CardTitle>
            </CardHeader>
            <CardContent className="pt-4 space-y-3">
              <div className="flex flex-wrap gap-2">
                {selected.map((item) => (
                  <Badge key={item.id} tone="ice">
                    <CheckCircle2 className="h-3 w-3" />
                    {item.label} (x{item.quantity || 1})
                  </Badge>
                ))}
              </div>

              {backups.length > 0 ? (
                <div className="border-t border-border-main pt-3 space-y-2">
                  <p className="text-xs font-semibold uppercase tracking-wider text-fg-secondary">
                    Configured Backups
                  </p>
                  {backups.map((item) => (
                    <div
                      key={item.id}
                      className="flex items-center justify-between rounded-lg border border-border-main bg-surface px-3 py-2 text-xs"
                    >
                      <span className="flex items-center gap-2 text-fg">
                        <ShieldCheck className="h-3.5 w-3.5 text-emerald-400" />
                        {item.backup.backup_name || `${item.label} Backup`}
                      </span>
                      <span className="text-fg-secondary">
                        Cap: {item.backup.backup_capacity} ·{" "}
                        {formatCurrency(item.backup.activation_cost_inr)}
                      </span>
                    </div>
                  ))}
                </div>
              ) : null}
            </CardContent>
          </Card>

          {dependencyWarnings.length > 0 ? (
            <div className="rounded-xl border border-amber-500/40 bg-amber-500/10 p-4 space-y-1.5">
              <p className="flex items-center gap-2 text-sm font-semibold text-amber-300">
                <AlertTriangle className="h-4 w-4" />
                Dependency Warnings
              </p>
              <ul className="list-disc pl-5 text-xs text-amber-200/90 space-y-1">
                {dependencyWarnings.map((w) => (
                  <li key={w}>{w}</li>
                ))}
              </ul>
            </div>
          ) : null}
        </div>

        <div className="lg:col-span-4">
          <BudgetSummary
            totalBudget={eventDetails.budget_inr}
            emergencyBudget={eventDetails.emergency_budget_inr}
            arrangementsConfig={arrangementsConfig}
          />
        </div>
      </div>

      <div className="flex items-center justify-between">
        <Button variant="secondary" onClick={onBack} disabled={isSubmitting}>
          Back
        </Button>
        <Button size="lg" onClick={onGenerateGraph} disabled={isSubmitting || selected.length === 0}>
          {isSubmitting ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin" />
              Generating Dependency Graph...
            </>
          ) : (
            <>
              <GitBranch className="h-4 w-4" />
              Generate Dependency Graph
            </>
          )}
        </Button>
      </div>
    </div>
  );
}
