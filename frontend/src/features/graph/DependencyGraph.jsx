"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  Background,
  Controls,
  MiniMap,
  ReactFlow,
  ReactFlowProvider,
  useNodesInitialized,
  useReactFlow,
} from "@xyflow/react";
import { Maximize2, Minimize2, RotateCcw, Scan } from "lucide-react";
import { ArrangementNode } from "./nodes/ArrangementNode";
import { adaptGraph } from "./utils/graphAdapter";
import { layoutGraph } from "./utils/graphLayout";
import { Button } from "@/components/ui/button";

const nodeTypes = {
  arrangement: ArrangementNode,
};

const EMPTY_STATUSES = {};
const EMPTY_ARRAY = [];
const FIT_VIEW_OPTIONS = { padding: 0.08, minZoom: 0.15, maxZoom: 1.05 };
const PRO_OPTIONS = { hideAttribution: true };

function getMinimapNodeColor(n) {
  const st = n.data?.status;
  if (st === "failed" || st === "blocked") return "#EF4444";
  if (st === "degraded") return "#F97316";
  if (st === "warning") return "#F59E0B";
  if (st === "recovering") return "var(--accent)";
  return "#22C55E";
}

function DependencyGraphInner({
  graph,
  mode = "review",
  nodeStatuses = EMPTY_STATUSES,
  affectedEdgeIds = EMPTY_ARRAY,
  recoveredNodeIds = EMPTY_ARRAY,
  selectedNodeId = null,
  categoryFilter = "all",
  onSelectNode,
  heightClass = "h-[540px]",
}) {
  const { fitView } = useReactFlow();
  const nodesInitialized = useNodesInitialized();
  const containerRef = useRef(null);
  const [nodes, setNodes] = useState([]);
  const [edges, setEdges] = useState([]);
  const [isFullscreen, setIsFullscreen] = useState(false);
  const positionCacheRef = useRef({});
  const lastTopologyRef = useRef("");
  const hasInitialFitRef = useRef(false);

  const fitWholeGraph = useCallback(
    (duration = 250) => {
      fitView({ ...FIT_VIEW_OPTIONS, duration });
    },
    [fitView]
  );

  // Guarantee the entire graph fits once custom node dimensions are measured
  useEffect(() => {
    if (!nodesInitialized || hasInitialFitRef.current) return;
    hasInitialFitRef.current = true;
    const raf1 = requestAnimationFrame(() => {
      requestAnimationFrame(() => fitWholeGraph(0));
    });
    return () => cancelAnimationFrame(raf1);
  }, [nodesInitialized, fitWholeGraph]);

  useEffect(() => {
    const onFullscreenChange = () => {
      setIsFullscreen(document.fullscreenElement === containerRef.current);
      setTimeout(() => fitWholeGraph(250), 80);
    };
    const onKeyDown = (e) => {
      if (e.key === "Escape" && !document.fullscreenElement) {
        setIsFullscreen((prev) => {
          if (prev) {
            setTimeout(() => fitWholeGraph(250), 80);
          }
          return false;
        });
      }
    };
    document.addEventListener("fullscreenchange", onFullscreenChange);
    window.addEventListener("keydown", onKeyDown);
    return () => {
      document.removeEventListener("fullscreenchange", onFullscreenChange);
      window.removeEventListener("keydown", onKeyDown);
    };
  }, [fitWholeGraph]);

  const toggleFullscreen = useCallback(async () => {
    const el = containerRef.current;
    if (!el) return;

    try {
      if (document.fullscreenElement === el) {
        await document.exitFullscreen();
        return;
      }
      if (isFullscreen) {
        setIsFullscreen(false);
        setTimeout(() => fitWholeGraph(250), 80);
        return;
      }
      if (typeof el.requestFullscreen === "function") {
        await el.requestFullscreen();
        return;
      }
    } catch {
      // Fall back to viewport-fixed fullscreen if browser blocks Fullscreen API
    }
    setIsFullscreen((prev) => !prev);
    setTimeout(() => fitWholeGraph(250), 80);
  }, [isFullscreen, fitWholeGraph]);

  const topologySignature = useMemo(() => {
    if (!graph) return "";
    const nIds = (graph.nodes || []).map((n) => n.id).join(",");
    const eIds = (graph.edges || []).map((e) => `${e.source}->${e.target}`).join(",");
    return `${nIds}|${eIds}`;
  }, [graph]);

  const applyDagreLayout = useCallback(
    (forceReset = false) => {
      if (!graph) return;
      const adapted = adaptGraph(graph, {
        nodeStatuses,
        affectedEdgeIds,
        recoveredNodeIds,
        selectedNodeId,
        categoryFilter,
        mode,
      });

      const laidOut = layoutGraph(adapted.nodes, adapted.edges);
      const nextCache = {};
      laidOut.nodes.forEach((n) => {
        nextCache[n.id] =
          !forceReset && positionCacheRef.current[n.id]
            ? positionCacheRef.current[n.id]
            : n.position;
      });
      positionCacheRef.current = nextCache;

      setNodes(
        laidOut.nodes.map((n) => ({
          ...n,
          position: nextCache[n.id],
        }))
      );
      setEdges(laidOut.edges);
      hasInitialFitRef.current = false;
      requestAnimationFrame(() => {
        requestAnimationFrame(() => fitWholeGraph(250));
      });
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [topologySignature, fitWholeGraph]
  );

  // Sync graph topology + status/filter styling without resetting positions or causing update loops
  useEffect(() => {
    if (!graph) return;

    const topologyChanged = lastTopologyRef.current !== topologySignature;
    if (topologyChanged) {
      lastTopologyRef.current = topologySignature;
      positionCacheRef.current = {};
      applyDagreLayout(true);
      return;
    }

    const adapted = adaptGraph(graph, {
      nodeStatuses,
      affectedEdgeIds,
      recoveredNodeIds,
      selectedNodeId,
      categoryFilter,
      mode,
    });

    setNodes((prev) =>
      adapted.nodes.map((n) => {
        const existing = prev.find((p) => p.id === n.id);
        return {
          ...(existing || {}),
          ...n,
          position:
            positionCacheRef.current[n.id] ||
            existing?.position ||
            n.position,
        };
      })
    );
    setEdges(adapted.edges);
  }, [
    graph,
    topologySignature,
    nodeStatuses,
    affectedEdgeIds,
    recoveredNodeIds,
    selectedNodeId,
    categoryFilter,
    mode,
    applyDagreLayout,
  ]);

  const handleNodesChange = useCallback((changes) => {
    setNodes((nds) => {
      const updated =
        typeof changes?.applyTo === "function" ? changes.applyTo(nds) : nds;
      updated.forEach((n) => {
        if (n.position) positionCacheRef.current[n.id] = n.position;
      });
      return updated;
    });
  }, []);

  const handleNodeClick = useCallback(
    (_, node) => {
      onSelectNode?.(node.id);
    },
    [onSelectNode]
  );

  const handlePaneClick = useCallback(() => {
    onSelectNode?.(null);
  }, [onSelectNode]);

  return (
    <div
      ref={containerRef}
      className={
        isFullscreen
          ? "fixed inset-0 z-50 h-dvh w-screen overflow-hidden bg-main"
          : `relative w-full overflow-hidden rounded-xl border border-border-main bg-main ${heightClass}`
      }
    >
      <div className="absolute right-3 top-3 z-10 flex items-center gap-2">
        <Button
          size="sm"
          variant="secondary"
          onClick={() => applyDagreLayout(true)}
          title="Reset automatic Dagre layout"
        >
          <RotateCcw className="h-3.5 w-3.5" />
          Reset Layout
        </Button>
        <Button
          size="sm"
          variant="secondary"
          onClick={() => fitWholeGraph(250)}
          title="Fit graph to view"
        >
          <Scan className="h-3.5 w-3.5" />
          Fit
        </Button>
        <Button
          size="sm"
          variant="secondary"
          onClick={toggleFullscreen}
          title={isFullscreen ? "Exit fullscreen" : "Open graph in fullscreen"}
          aria-pressed={isFullscreen}
        >
          {isFullscreen ? (
            <>
              <Minimize2 className="h-3.5 w-3.5" />
              Exit
            </>
          ) : (
            <>
              <Maximize2 className="h-3.5 w-3.5" />
              Fullscreen
            </>
          )}
        </Button>
      </div>

      <ReactFlow
        nodes={nodes}
        edges={edges}
        nodeTypes={nodeTypes}
        onNodesChange={handleNodesChange}
        onNodeClick={handleNodeClick}
        onPaneClick={handlePaneClick}
        fitView
        fitViewOptions={FIT_VIEW_OPTIONS}
        minZoom={0.15}
        maxZoom={1.75}
        proOptions={PRO_OPTIONS}
      >
        <Background color="var(--graph-grid)" gap={20} size={1} />
        <Controls />
        <MiniMap
          nodeColor={getMinimapNodeColor}
          maskColor="var(--graph-mask)"
        />
      </ReactFlow>
    </div>
  );
}

export function DependencyGraph(props) {
  return (
    <ReactFlowProvider>
      <DependencyGraphInner {...props} />
    </ReactFlowProvider>
  );
}
