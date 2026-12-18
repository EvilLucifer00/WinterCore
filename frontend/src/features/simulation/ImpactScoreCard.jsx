"use client";

import { Clock, Users, XCircle } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { ImpactBar } from "@/components/charts/ImpactBar";
import { getSeverityFromScore } from "@/constants/nodeStatus";
import { formatDuration } from "@/utils/formatDuration";

export function ImpactScoreCard({ simulation, activeStepScore = null }) {
  if (!simulation) {
    return (
      <Card>
        <CardHeader className="border-b border-border-main">
          <CardTitle className="text-sm">Impact Assessment</CardTitle>
        </CardHeader>
        <CardContent className="p-5 text-xs text-fg-secondary">
          Run a failure scenario to calculate operational impact, attendee exposure, and schedule delay.
        </CardContent>
      </Card>
    );
  }

  const score = activeStepScore ?? simulation.impact_score ?? 0;
  const sev = getSeverityFromScore(score);
  const failedCount =
    1 + (simulation.directly_affected?.length || 0) + (simulation.indirectly_affected?.length || 0);

  return (
    <Card>
      <CardHeader className="border-b border-border-main">
        <div className="flex items-center justify-between">
          <CardTitle className="text-sm">Impact Assessment</CardTitle>
          <Badge className={sev.bg + " " + sev.color}>{sev.label}</Badge>
        </div>
      </CardHeader>
      <CardContent className="space-y-4 pt-4">
        <div className="flex items-baseline justify-between">
          <span className="text-3xl font-bold tracking-tight text-fg">{score}</span>
          <span className="text-xs text-fg-secondary">out of 100</span>
        </div>

        <ImpactBar score={score} label="Severity Index" showScore={false} />

        <div className="grid grid-cols-2 gap-2.5 text-xs">
          <div className="rounded-lg border border-border-main bg-surface p-2.5">
            <span className="flex items-center gap-1 text-fg-secondary">
              <Users className="h-3.5 w-3.5 text-fg-secondary" />
              Affected Guests
            </span>
            <p className="mt-1 font-semibold text-sm text-fg">
              {Number(simulation.affected_attendees || 0).toLocaleString("en-IN")}
            </p>
          </div>
          <div className="rounded-lg border border-border-main bg-surface p-2.5">
            <span className="flex items-center gap-1 text-fg-secondary">
              <Clock className="h-3.5 w-3.5 text-amber-400" />
              Schedule Delay
            </span>
            <p className="mt-1 font-semibold text-sm text-fg">
              +{formatDuration(simulation.schedule_delay_minutes || 0)}
            </p>
          </div>
        </div>

        <div className="flex items-center justify-between text-xs border-t border-border-main pt-3">
          <span className="text-fg-secondary">Impacted Arrangements</span>
          <span className="inline-flex items-center gap-1 font-semibold text-red-400">
            <XCircle className="h-3.5 w-3.5" />
            {failedCount} nodes
          </span>
        </div>

        {simulation.resource_shortages?.length > 0 ? (
          <div className="space-y-1.5 border-t border-border-main pt-3 text-xs">
            <p className="font-semibold text-fg-secondary">Resource Shortages</p>
            {simulation.resource_shortages.map((s) => (
              <div
                key={s.resource}
                className="flex items-center justify-between rounded bg-surface px-2.5 py-1.5 border border-border-main"
              >
                <span className="text-fg truncate">{s.resource}</span>
                <span className="font-mono text-red-300">
                  {s.available}/{s.required} {s.unit}
                </span>
              </div>
            ))}
          </div>
        ) : null}
      </CardContent>
    </Card>
  );
}
