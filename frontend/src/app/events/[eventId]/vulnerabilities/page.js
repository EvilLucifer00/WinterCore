"use client";

import { Suspense, use } from "react";
import { useRouter } from "next/navigation";
import { AlertTriangle, RefreshCw, ShieldAlert } from "lucide-react";
import { toast } from "sonner";
import { DashboardLayout } from "@/layouts/DashboardLayout";
import { PageHeader } from "@/components/common/PageHeader";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { LoadingSpinner, ErrorState } from "@/components/common/States";
import { VulnerabilityChart } from "@/components/charts/VulnerabilityChart";
import { VulnerabilityTable } from "@/features/vulnerability/VulnerabilityTable";
import { useBatchSimulation, useRunBatchSimulation } from "@/hooks/useRecovery";
import { ROUTES } from "@/constants/routes";

export default function VulnerabilityPage({ params }) {
  return (
    <Suspense
      fallback={
        <DashboardLayout>
          <LoadingSpinner label="Running all failure scenarios..." />
        </DashboardLayout>
      }
    >
      <VulnerabilityContent params={params} />
    </Suspense>
  );
}

function VulnerabilityContent({ params }) {
  const { eventId } = use(params);
  const router = useRouter();

  const batchQuery = useBatchSimulation(eventId);
  const rerunMutation = useRunBatchSimulation(eventId);

  const handleRerun = async () => {
    try {
      await rerunMutation.mutateAsync();
      toast.success("All failure scenarios re-evaluated");
    } catch {
      toast.error("Failed to run batch simulations");
    }
  };

  if (batchQuery.isLoading) {
    return (
      <DashboardLayout>
        <LoadingSpinner label="Running all failure scenarios..." />
      </DashboardLayout>
    );
  }

  if (batchQuery.isError) {
    return (
      <DashboardLayout>
        <ErrorState onRetry={batchQuery.refetch} />
      </DashboardLayout>
    );
  }

  const batch = batchQuery.data;
  const criticalCount = (batch?.results || []).filter((r) => r.severity === "Critical").length;
  const topRisk = batch?.results?.[0];

  return (
    <DashboardLayout>
      <PageHeader
        title="Vulnerability Assessment"
        description="Batch stress-test across all applicable failure scenarios to rank single points of failure."
        actions={
          <Button onClick={handleRerun} disabled={rerunMutation.isPending}>
            <RefreshCw className={`h-4 w-4 ${rerunMutation.isPending ? "animate-spin" : ""}`} />
            Re-run All Scenarios
          </Button>
        }
      />

      <div className="grid divide-y rounded-xl border border-border-main bg-card sm:grid-cols-3 sm:divide-x sm:divide-y-0 divide-border-main">
        <div className="px-5 py-3.5">
          <p className="text-xs font-medium text-fg-secondary">Scenarios evaluated</p>
          <p className="mt-1 text-2xl font-semibold tabular-nums text-fg">
            {batch?.total_scenarios || 0}
          </p>
        </div>
        <div className="px-5 py-3.5">
          <p className="text-xs font-medium text-fg-secondary">Critical risks</p>
          <p className="mt-1 text-2xl font-semibold tabular-nums text-red-400">
            {criticalCount}
          </p>
        </div>
        <div className="px-5 py-3.5">
          <p className="text-xs font-medium text-fg-secondary">Highest disruption</p>
          <p className="mt-1 truncate text-base font-semibold tabular-nums text-fg">
            {topRisk?.scenario_label || "—"} ({topRisk?.impact_score || 0}/100)
          </p>
        </div>
      </div>

      <div className="grid gap-5 lg:grid-cols-12">
        <Card className="lg:col-span-8">
          <CardHeader className="border-b border-border-main">
            <CardTitle className="text-sm">Impact Score Comparison Across Scenarios</CardTitle>
          </CardHeader>
          <CardContent className="pt-4">
            <VulnerabilityChart results={batch?.results || []} />
          </CardContent>
        </Card>

        <Card className="lg:col-span-4">
          <CardHeader className="border-b border-border-main">
            <CardTitle className="flex items-center gap-2 text-sm">
              <ShieldAlert className="h-4 w-4 text-red-400" />
              Critical Single-Point Dependencies
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 pt-4">
            {(batch?.critical_dependencies || []).map((dep) => (
              <div
                key={dep.node_id}
                className="flex items-center justify-between rounded-lg border border-border-main bg-surface p-3 text-xs"
              >
                <div>
                  <p className="font-semibold text-fg">{dep.label}</p>
                  <p className="mt-0.5 text-fg-secondary">
                    {dep.dependent_count} downstream dependents
                  </p>
                </div>
                <Badge tone="failed">
                  <AlertTriangle className="h-3 w-3" />
                  Avg {dep.avg_impact}
                </Badge>
              </div>
            ))}
          </CardContent>
        </Card>
      </div>

      <VulnerabilityTable
        results={batch?.results || []}
        onOpenSimulation={(simId) => router.push(`${ROUTES.SIMULATE(eventId)}?sim=${simId}`)}
        onGenerateRecovery={(simId) => router.push(ROUTES.RECOVERY(simId))}
      />
    </DashboardLayout>
  );
}
