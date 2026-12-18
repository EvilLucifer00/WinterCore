"use client";

import { Suspense, use, useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  Filter,
  GitBranch,
  ShieldCheck,
} from "lucide-react";
import { toast } from "sonner";
import { DashboardLayout } from "@/layouts/DashboardLayout";
import { PageHeader } from "@/components/common/PageHeader";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { LoadingSpinner, ErrorState } from "@/components/common/States";
import { DependencyGraph } from "@/features/graph/DependencyGraph";
import { GraphLegend } from "@/features/graph/GraphLegend";
import { NodeDetailsPanel } from "@/features/graph/NodeDetailsPanel";
import { DependencyEditor } from "@/features/graph/DependencyEditor";
import { useEvent } from "@/hooks/useEvent";
import { useGraph, useUpdateGraph, useValidateGraph } from "@/hooks/useGraph";
import { useGraphStore } from "@/store/graphStore";
import { useEventStore } from "@/store/eventStore";
import { ROUTES } from "@/constants/routes";
import { cn } from "@/lib/utils";

export default function GraphReviewPage({ params }) {
  return (
    <Suspense
      fallback={
        <DashboardLayout>
          <LoadingSpinner label="Building dependency graph..." />
        </DashboardLayout>
      }
    >
      <GraphReviewContent params={params} />
    </Suspense>
  );
}

function GraphReviewContent({ params }) {
  const { eventId } = use(params);
  const router = useRouter();

  const eventQuery = useEvent(eventId);
  const graphQuery = useGraph(eventId);
  const updateGraphMutation = useUpdateGraph(eventId);
  const validateGraphMutation = useValidateGraph(eventId);

  const selectedNodeId = useGraphStore((s) => s.selectedNodeId);
  const setSelectedNodeId = useGraphStore((s) => s.setSelectedNodeId);
  const categoryFilter = useGraphStore((s) => s.categoryFilter);
  const setCategoryFilter = useGraphStore((s) => s.setCategoryFilter);
  const validationResult = useGraphStore((s) => s.validationResult);
  const setValidationResult = useGraphStore((s) => s.setValidationResult);
  const setLastCreatedEventId = useEventStore((s) => s.setLastCreatedEventId);

  const [editingNodeId, setEditingNodeId] = useState(null);

  useEffect(() => {
    setLastCreatedEventId(eventId);
  }, [eventId, setLastCreatedEventId]);

  useEffect(() => {
    if (graphQuery.data) {
      validateGraphMutation.mutate(graphQuery.data, {
        onSuccess: (res) => setValidationResult(res),
      });
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [graphQuery.data]);

  const categories = useMemo(() => {
    const types = new Set((graphQuery.data?.nodes || []).map((n) => n.type));
    return ["all", ...Array.from(types)];
  }, [graphQuery.data]);

  const handleSaveDependencies = async (updatedGraph) => {
    try {
      const validation = await validateGraphMutation.mutateAsync(updatedGraph);
      setValidationResult(validation);
      if (!validation.valid) {
        toast.error(validation.errors?.[0] || "Invalid dependency graph");
        return;
      }
      await updateGraphMutation.mutateAsync(updatedGraph);
      setEditingNodeId(null);
      toast.success("Dependencies updated and validated");
    } catch {
      toast.error("Failed to save dependency changes");
    }
  };

  if (graphQuery.isLoading || eventQuery.isLoading) {
    return (
      <DashboardLayout>
        <LoadingSpinner label="Building dependency graph..." />
      </DashboardLayout>
    );
  }

  if (graphQuery.isError) {
    return (
      <DashboardLayout>
        <ErrorState onRetry={graphQuery.refetch} />
      </DashboardLayout>
    );
  }

  const graph = graphQuery.data;
  const hasErrors = validationResult && !validationResult.valid;

  return (
    <DashboardLayout>
      <PageHeader
        title={eventQuery.data?.name || "Dependency Graph Review"}
        description="Inspect arrangement relationships, filter categories, and validate operational dependencies before simulating failures."
        badge={
          <div className="flex items-center gap-2">
            <Badge tone="ice">
              <GitBranch className="h-3 w-3" />
              {graph?.nodes?.length || 0} nodes
            </Badge>
            <Badge tone="default">{graph?.edges?.length || 0} connections</Badge>
          </div>
        }
        actions={
          <Button
            disabled={hasErrors}
            onClick={() => router.push(ROUTES.SIMULATE(eventId))}
          >
            <Activity className="h-4 w-4" />
            Confirm & Open Simulation Center
          </Button>
        }
      />

      <div className="grid gap-5 lg:grid-cols-12">
        {/* Left panel: Categories & filters */}
        <Card className="lg:col-span-2 h-fit">
          <CardHeader className="border-b border-border-main">
            <CardTitle className="flex items-center gap-2 text-xs uppercase tracking-wider text-fg-secondary">
              <Filter className="h-3.5 w-3.5 text-fg-secondary" />
              Categories
            </CardTitle>
          </CardHeader>
          <CardContent className="p-2 space-y-1">
            {categories.map((cat) => {
              const count =
                cat === "all"
                  ? graph?.nodes?.length || 0
                  : (graph?.nodes || []).filter((n) => n.type === cat).length;
              return (
                <button
                  key={cat}
                  type="button"
                  onClick={() => setCategoryFilter(cat)}
                  className={cn(
                    "flex w-full items-center justify-between rounded-lg px-3 py-2 text-xs capitalize transition-colors cursor-pointer",
                    categoryFilter === cat
                      ? "bg-sky-500/15 text-fg-secondary border border-sky-500/35"
                      : "text-fg-secondary hover:bg-surface hover:text-fg border border-transparent"
                  )}
                >
                  <span>{cat}</span>
                  <span className="font-mono text-[11px]">{count}</span>
                </button>
              );
            })}
          </CardContent>
        </Card>

        {/* Center: Interactive dependency graph */}
        <div className="lg:col-span-7 space-y-3">
          <DependencyGraph
            graph={graph}
            mode="review"
            selectedNodeId={selectedNodeId}
            categoryFilter={categoryFilter}
            onSelectNode={(id) => {
              setSelectedNodeId(id);
              setEditingNodeId(null);
            }}
            heightClass="h-[560px]"
          />
          <GraphLegend />
        </div>

        {/* Right panel: Selected node inspector & dependency editor */}
        <div className="lg:col-span-3 space-y-4">
          <NodeDetailsPanel
            graph={graph}
            selectedNodeId={selectedNodeId}
            editable
            onEditDependencies={(id) => setEditingNodeId(id)}
          />

          {editingNodeId ? (
            <DependencyEditor
              key={editingNodeId}
              graph={graph}
              targetNodeId={editingNodeId}
              isSaving={updateGraphMutation.isPending || validateGraphMutation.isPending}
              onSaveDraft={handleSaveDependencies}
              onCancel={() => setEditingNodeId(null)}
            />
          ) : null}
        </div>
      </div>

      {/* Bottom validation bar */}
      <Card>
        <CardContent className="flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between">
          <div className="space-y-1">
            {hasErrors ? (
              <div className="flex items-center gap-2 text-sm font-semibold text-red-400">
                <AlertTriangle className="h-4 w-4" />
                {validationResult.errors.join(" ")}
              </div>
            ) : (
              <div className="flex items-center gap-2 text-sm font-semibold text-emerald-400">
                <CheckCircle2 className="h-4 w-4" />
                Dependency graph validated — acyclic and ready for failure simulation.
              </div>
            )}
            {validationResult?.warnings?.length > 0 ? (
              <p className="text-xs text-amber-300">
                Warnings: {validationResult.warnings.join(" · ")}
              </p>
            ) : null}
          </div>

          <Button
            variant="secondary"
            onClick={() => router.push(ROUTES.VULNERABILITIES(eventId))}
          >
            <ShieldCheck className="h-4 w-4 text-fg-secondary" />
            Run All Failure Scenarios
          </Button>
        </CardContent>
      </Card>
    </DashboardLayout>
  );
}
