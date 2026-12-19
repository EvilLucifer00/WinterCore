"use client";

import { Suspense, use, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { FileText, Play, RotateCcw, Sparkles } from "lucide-react";
import { toast } from "sonner";
import { DashboardLayout } from "@/layouts/DashboardLayout";
import { PageHeader } from "@/components/common/PageHeader";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { LoadingSpinner, ErrorState } from "@/components/common/States";
import { DependencyGraph } from "@/features/graph/DependencyGraph";
import { GraphLegend } from "@/features/graph/GraphLegend";
import { AgentActivityPanel } from "@/features/recovery/AgentActivityPanel";
import { ConstraintViolationCard } from "@/features/recovery/ConstraintViolationCard";
import { RecoveryPlanCard } from "@/features/recovery/RecoveryPlanCard";
import { BeforeAfterComparison } from "@/features/recovery/BeforeAfterComparison";
import { useGraph } from "@/hooks/useGraph";
import { useSimulation } from "@/hooks/useSimulation";
import { useRecovery } from "@/hooks/useRecovery";
import { recoveryApi } from "@/api/recoveryApi";
import { USE_MOCKS } from "@/api/client";
import { useSimulationStore } from "@/store/simulationStore";
import { ROUTES } from "@/constants/routes";
import { extractErrorMessage } from "@/utils/errorHandler";

export default function RecoveryPage({ params }) {
  return (
    <Suspense
      fallback={
        <DashboardLayout>
          <LoadingSpinner label="Running AI recovery agent & constraint validator..." />
        </DashboardLayout>
      }
    >
      <RecoveryContent params={params} />
    </Suspense>
  );
}

function RecoveryContent({ params }) {
  const { simulationId } = use(params);
  const router = useRouter();

  const simQuery = useSimulation(simulationId);
  const eventId = simQuery.data?.event_id || "evt_001";
  const graphQuery = useGraph(eventId);
  const recoveryQuery = useRecovery(simulationId);

  const selectedCandidateId = useSimulationStore((s) => s.selectedCandidateId);
  const setSelectedCandidateId = useSimulationStore((s) => s.setSelectedCandidateId);
  const setActiveSimulationId = useSimulationStore((s) => s.setActiveSimulationId);

  const [replayState, setReplayState] = useState("recovered"); // "failure" | "recovered"
  const [selectedNodeId, setSelectedNodeId] = useState(null);

  useEffect(() => {
    setActiveSimulationId(simulationId);
  }, [simulationId, setActiveSimulationId]);

  useEffect(() => {
    if (recoveryQuery.data?.recommended_plan_id) {
      setSelectedCandidateId(recoveryQuery.data.recommended_plan_id);
    }
  }, [recoveryQuery.data, setSelectedCandidateId]);

  const handleReplayRecovery = async () => {
    setReplayState("failure");
    toast.info("Loaded pre-recovery failure snapshot...");
    if (!USE_MOCKS) {
      try {
        await recoveryApi.replay(simulationId, {
          plan_id: selectedCandidateId || undefined,
        });
      } catch (err) {
        toast.error(extractErrorMessage(err, "Recovery replay failed"));
        return;
      }
    }
    setTimeout(() => {
      setReplayState("recovered");
      toast.success("Applied validated AI recovery plan");
    }, 900);
  };

  if (simQuery.isLoading || recoveryQuery.isLoading || graphQuery.isLoading) {
    return (
      <DashboardLayout>
        <LoadingSpinner label="Running AI recovery agent & constraint validator..." />
      </DashboardLayout>
    );
  }

  if (simQuery.isError || recoveryQuery.isError) {
    return (
      <DashboardLayout>
        <ErrorState
          onRetry={() => {
            simQuery.refetch();
            recoveryQuery.refetch();
          }}
        />
      </DashboardLayout>
    );
  }

  const simulation = simQuery.data;
  const recovery = recoveryQuery.data;
  const candidates = recovery?.candidates || [];
  const rejectedCandidates = candidates.filter((c) => !c.is_feasible);
  const activeStatuses =
    replayState === "failure"
      ? simulation?.node_statuses || {}
      : recovery?.recovered_graph_state || {};
  const recoveredNodeIds =
    replayState === "recovered" ? recovery?.activated_backup_nodes || [] : [];

  const displayScore =
    replayState === "failure"
      ? recovery?.comparison?.before?.impact_score ?? simulation?.impact_score
      : recovery?.comparison?.after?.impact_score ?? 30;

  return (
    <DashboardLayout>
      <PageHeader
        title="Agentic AI Recovery Dashboard"
        description={`Simulation ${simulationId} · Inspect agent tool calls, rejected constraints, and validated recovery outcomes.`}
        badge={
          <Badge tone={replayState === "recovered" ? "healthy" : "failed"}>
            {replayState === "recovered"
              ? `Recovered Impact: ${displayScore}/100`
              : `Failure Snapshot: ${displayScore}/100`}
          </Badge>
        }
        actions={
          <>
            <Button variant="secondary" onClick={handleReplayRecovery}>
              <Play className="h-4 w-4 text-fg-secondary" />
              Replay Recovery
            </Button>
            <Button
              variant="secondary"
              onClick={() =>
                setReplayState((s) => (s === "recovered" ? "failure" : "recovered"))
              }
            >
              <RotateCcw className="h-4 w-4" />
              {replayState === "recovered" ? "View Failure State" : "View Recovered State"}
            </Button>
            <Button onClick={() => router.push(ROUTES.REPORT(simulationId))}>
              <FileText className="h-4 w-4" />
              Preventive Report
            </Button>
          </>
        }
      />

      {/* Before vs After Comparison */}
      <BeforeAfterComparison comparison={recovery?.comparison} />

      {/* Candidate Plans */}
      <div className="space-y-3">
        <div className="flex items-center gap-2">
          <Sparkles className="h-4 w-4 text-accent-ai" />
          <h2 className="text-base font-semibold text-fg">
            Evaluated Recovery Strategies ({candidates.length})
          </h2>
        </div>
        <div className="grid gap-4 md:grid-cols-3">
          {candidates.map((cand) => (
            <RecoveryPlanCard
              key={cand.plan_id}
              candidate={cand}
              isSelected={cand.plan_id === selectedCandidateId}
              onSelect={setSelectedCandidateId}
            />
          ))}
        </div>
      </div>

      {/* Constraint Violations for Rejected Candidates */}
      {rejectedCandidates.length > 0 ? (
        <div className="grid gap-4 lg:grid-cols-2">
          {rejectedCandidates.map((cand) => (
            <ConstraintViolationCard key={cand.plan_id} candidate={cand} />
          ))}
        </div>
      ) : null}

      {/* Recovery Graph Replay + Agent Tool Execution */}
      <div className="grid gap-5 lg:grid-cols-12">
        <div className="lg:col-span-7 space-y-3">
          <DependencyGraph
            graph={graphQuery.data}
            mode={replayState === "recovered" ? "recovery" : "simulation"}
            nodeStatuses={activeStatuses}
            affectedEdgeIds={
              replayState === "failure" ? simulation?.affected_edge_ids || [] : []
            }
            recoveredNodeIds={recoveredNodeIds}
            selectedNodeId={selectedNodeId}
            onSelectNode={setSelectedNodeId}
            heightClass="h-[480px]"
          />
          <GraphLegend />
        </div>

        <div className="lg:col-span-5">
          <AgentActivityPanel activity={recovery?.agent_activity || []} />
        </div>
      </div>
    </DashboardLayout>
  );
}
