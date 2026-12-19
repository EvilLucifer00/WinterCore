"use client";

import { Suspense, use, useEffect, useMemo, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { Sparkles } from "lucide-react";
import { toast } from "sonner";
import { DashboardLayout } from "@/layouts/DashboardLayout";
import { PageHeader } from "@/components/common/PageHeader";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { LoadingSpinner, ErrorState } from "@/components/common/States";
import { DependencyGraph } from "@/features/graph/DependencyGraph";
import { GraphLegend } from "@/features/graph/GraphLegend";
import { SimulationMetrics } from "@/features/simulation/SimulationMetrics";
import { ScenarioSelector } from "@/features/simulation/ScenarioSelector";
import { FailureConfigForm } from "@/features/simulation/FailureConfigForm";
import { ImpactScoreCard } from "@/features/simulation/ImpactScoreCard";
import { AffectedNodesList } from "@/features/simulation/AffectedNodesList";
import { SimulationTimeline } from "@/features/simulation/SimulationTimeline";
import { useEvent } from "@/hooks/useEvent";
import { useGraph } from "@/hooks/useGraph";
import { useRunSimulation, useScenarios, useSimulation } from "@/hooks/useSimulation";
import { useSimulationStore } from "@/store/simulationStore";
import { useEventStore } from "@/store/eventStore";
import { ROUTES } from "@/constants/routes";
import { extractErrorMessage } from "@/utils/errorHandler";

export default function SimulationPage({ params }) {
  return (
    <Suspense
      fallback={
        <DashboardLayout>
          <LoadingSpinner label="Initializing Simulation Command Center..." />
        </DashboardLayout>
      }
    >
      <SimulationPageContent params={params} />
    </Suspense>
  );
}

function SimulationPageContent({ params }) {
  const { eventId } = use(params);
  const router = useRouter();
  const searchParams = useSearchParams();
  const simIdParam = searchParams.get("sim");

  const eventQuery = useEvent(eventId);
  const graphQuery = useGraph(eventId);
  const scenariosQuery = useScenarios(eventId);
  const runSimMutation = useRunSimulation();

  const {
    selectedScenarioId,
    targetNodeId,
    severity,
    activeSimulationId,
    playbackStep,
    isPlaying,
    setSelectedScenarioId,
    setTargetNodeId,
    setSeverity,
    setActiveSimulationId,
    setPlaybackStep,
    setIsPlaying,
  } = useSimulationStore();

  const setLastCreatedEventId = useEventStore((s) => s.setLastCreatedEventId);
  const [selectedNodeId, setSelectedNodeId] = useState(null);
  const [overrideSimulation, setOverrideSimulation] = useState(null);

  const simToFetch = simIdParam || (eventId === "evt_001" ? activeSimulationId || "sim_001" : null);
  const initialSimQuery = useSimulation(simToFetch);

  const activeSimulation =
    overrideSimulation === "reset"
      ? null
      : overrideSimulation || initialSimQuery.data || null;

  useEffect(() => {
    setLastCreatedEventId(eventId);
  }, [eventId, setLastCreatedEventId]);

  useEffect(() => {
    if (overrideSimulation === null && initialSimQuery.data?.logs?.length) {
      setPlaybackStep(1);
      if (initialSimQuery.data.logs.length > 1) {
        setIsPlaying(true);
      }
    }
  }, [initialSimQuery.data, overrideSimulation, setPlaybackStep, setIsPlaying]);

  // Ensure targetNodeId points to a valid node in this event's graph
  useEffect(() => {
    const nodes = graphQuery.data?.nodes || [];
    if (nodes.length > 0 && !nodes.some((n) => n.id === targetNodeId)) {
      setTargetNodeId(nodes[0].id);
    }
  }, [graphQuery.data, targetNodeId, setTargetNodeId]);

  // Playback timer
  const logs = useMemo(() => activeSimulation?.logs || [], [activeSimulation]);
  useEffect(() => {
    if (!isPlaying || logs.length === 0) return;
    if (playbackStep >= logs.length) {
      setIsPlaying(false);
      return;
    }
    const timer = setTimeout(() => {
      setPlaybackStep(playbackStep + 1);
    }, 650);
    return () => clearTimeout(timer);
  }, [isPlaying, playbackStep, logs.length, setPlaybackStep, setIsPlaying]);

  // Compute progressive node statuses & affected edge IDs up to playbackStep
  const { progressiveStatuses, progressiveEdges, progressiveScore } = useMemo(() => {
    const base = {};
    (graphQuery.data?.nodes || []).forEach((n) => {
      base[n.id] = "healthy";
    });
    if (!activeSimulation || playbackStep === 0) {
      return { progressiveStatuses: base, progressiveEdges: [], progressiveScore: 0 };
    }

    const edgeSet = new Set();
    const visibleLogs = logs.slice(0, playbackStep);
    visibleLogs.forEach((log) => {
      if (log.node_id && log.status) {
        base[log.node_id] = log.status;
      }
      (log.edge_ids || []).forEach((eid) => edgeSet.add(eid));
    });

    const isComplete = playbackStep >= logs.length;
    const score = isComplete
      ? activeSimulation.impact_score
      : Math.round((activeSimulation.impact_score * playbackStep) / Math.max(1, logs.length));

    return {
      progressiveStatuses: base,
      progressiveEdges: Array.from(edgeSet),
      progressiveScore: score,
    };
  }, [graphQuery.data, activeSimulation, logs, playbackStep]);

  const handleRunSimulation = async (extraParams) => {
    if (runSimMutation.isPending) return;
    try {
      const result = await runSimMutation.mutateAsync({
        event_id: eventId,
        scenario: {
          type: selectedScenarioId,
          target_node: targetNodeId,
          severity,
          parameters:
            extraParams && typeof extraParams === "object" ? extraParams : {},
        },
      });
      setOverrideSimulation(result);
      setActiveSimulationId(result.simulation_id);
      setPlaybackStep(1);
      setIsPlaying(true);
      toast.success(`Simulation ${result.simulation_id} started`);
    } catch (err) {
      toast.error(extractErrorMessage(err, "Failed to run simulation"));
    }
  };

  const handleReset = () => {
    setIsPlaying(false);
    setPlaybackStep(0);
    setOverrideSimulation("reset");
    toast.info("Simulation reset to healthy baseline");
  };

  const handleReplay = () => {
    if (!activeSimulation) return;
    setPlaybackStep(1);
    setIsPlaying(true);
  };

  if (eventQuery.isLoading || graphQuery.isLoading) {
    return (
      <DashboardLayout>
        <LoadingSpinner label="Initializing Simulation Command Center..." />
      </DashboardLayout>
    );
  }

  if (eventQuery.isError || graphQuery.isError) {
    return (
      <DashboardLayout>
        <ErrorState
          onRetry={() => {
            eventQuery.refetch();
            graphQuery.refetch();
          }}
        />
      </DashboardLayout>
    );
  }

  const graph = graphQuery.data;
  const affectedCount = Object.values(progressiveStatuses).filter((s) => s !== "healthy").length;

  return (
    <DashboardLayout>
      <PageHeader
        title="Simulation Command Center"
        description={`${eventQuery.data?.name || "Event"} · Inject disruptions and watch real-time cascade propagation.`}
        badge={
          activeSimulation ? (
            <Badge tone="failed">{activeSimulation.scenario?.label}</Badge>
          ) : (
            <Badge tone="healthy">Healthy Baseline</Badge>
          )
        }
        actions={
          <Button
            variant="ai"
            disabled={!activeSimulation}
            onClick={() =>
              router.push(ROUTES.RECOVERY(activeSimulation?.simulation_id || "sim_001"))
            }
          >
            <Sparkles className="h-4 w-4" />
            View AI Recovery
          </Button>
        }
      />

      <SimulationMetrics
        arrangementsCount={graph?.nodes?.length || 0}
        dependenciesCount={graph?.edges?.length || 0}
        affectedNodesCount={affectedCount}
        impactScore={progressiveScore}
      />

      {/* 3-Column Command Center */}
      <div className="grid gap-4 lg:grid-cols-12">
        {/* Left panel (~22% -> 3 cols) */}
        <Card className="lg:col-span-3 h-fit">
          <CardHeader className="border-b border-border-main">
            <CardTitle className="text-sm">Scenario Controls</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4 pt-4">
            <ScenarioSelector
              scenarios={scenariosQuery.data || []}
              selectedScenarioId={selectedScenarioId}
              onSelectScenario={(sc) =>
                setSelectedScenarioId(sc.id, sc.default_target_node, sc.default_severity)
              }
            />
            <FailureConfigForm
              scenarioId={selectedScenarioId}
              nodes={graph?.nodes || []}
              targetNodeId={targetNodeId}
              severity={severity}
              onTargetNodeChange={setTargetNodeId}
              onSeverityChange={setSeverity}
              onRunSimulation={handleRunSimulation}
              onRunAllScenarios={() => router.push(ROUTES.VULNERABILITIES(eventId))}
              onResetSimulation={handleReset}
              onReplaySimulation={handleReplay}
              onGenerateRecovery={() =>
                router.push(ROUTES.RECOVERY(activeSimulation?.simulation_id || "sim_001"))
              }
              isRunning={runSimMutation.isPending}
              hasSimulationResult={Boolean(activeSimulation)}
            />
          </CardContent>
        </Card>

        {/* Center panel (~53% -> 6 cols) */}
        <div className="lg:col-span-6 space-y-3">
          <DependencyGraph
            graph={graph}
            mode={playbackStep > 0 ? "simulation" : "review"}
            nodeStatuses={progressiveStatuses}
            affectedEdgeIds={progressiveEdges}
            selectedNodeId={selectedNodeId}
            onSelectNode={setSelectedNodeId}
            heightClass="h-[530px]"
          />
          <GraphLegend />
        </div>

        {/* Right panel (~25% -> 3 cols) */}
        <div className="lg:col-span-3 space-y-4">
          <ImpactScoreCard
            simulation={activeSimulation}
            activeStepScore={playbackStep > 0 ? progressiveScore : 0}
          />
          <AffectedNodesList
            graph={graph}
            simulation={activeSimulation}
            currentStatuses={progressiveStatuses}
          />
        </div>
      </div>

      {/* Bottom full-width timeline */}
      <SimulationTimeline
        logs={logs}
        playbackStep={playbackStep}
        isPlaying={isPlaying}
        onTogglePlay={() => {
          if (playbackStep >= logs.length) setPlaybackStep(1);
          setIsPlaying(!isPlaying);
        }}
        onStepSelect={(step) => {
          setIsPlaying(false);
          setPlaybackStep(step);
        }}
        onResetPlayback={() => {
          setIsPlaying(false);
          setPlaybackStep(0);
        }}
      />
    </DashboardLayout>
  );
}
