"use client";

import { Pause, Play, RotateCcw, Terminal } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { StatusBadge } from "@/components/common/StatusBadge";
import { cn } from "@/lib/utils";

export function SimulationTimeline({
  logs = [],
  playbackStep = 0,
  isPlaying = false,
  onTogglePlay,
  onStepSelect,
  onResetPlayback,
}) {
  return (
    <Card>
      <CardHeader className="border-b border-border-main flex-row flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <Terminal className="h-4 w-4 text-fg-secondary" />
          <CardTitle className="text-sm">Simulation Cascade Timeline & Execution Logs</CardTitle>
        </div>

        <div className="flex items-center gap-2">
          <Button size="sm" variant="secondary" onClick={onTogglePlay} disabled={logs.length === 0}>
            {isPlaying ? (
              <>
                <Pause className="h-3.5 w-3.5" />
                Pause
              </>
            ) : (
              <>
                <Play className="h-3.5 w-3.5" />
                Play Cascade
              </>
            )}
          </Button>
          <Button size="sm" variant="ghost" onClick={onResetPlayback} disabled={logs.length === 0}>
            <RotateCcw className="h-3.5 w-3.5" />
            Step 0
          </Button>
        </div>
      </CardHeader>
      <CardContent className="p-3">
        {logs.length === 0 ? (
          <p className="p-3 text-xs text-fg-secondary">
            No simulation logs yet. Run a scenario to record cascading failure propagation.
          </p>
        ) : (
          <div className="space-y-1.5 max-h-60 overflow-y-auto font-mono text-xs">
            {logs.map((log, idx) => {
              const isReached = idx < playbackStep;
              const isCurrent = idx === playbackStep - 1;
              return (
                <button
                  key={`${log.step}-${idx}`}
                  type="button"
                  onClick={() => onStepSelect?.(idx + 1)}
                  className={cn(
                    "flex w-full items-center justify-between gap-3 rounded-lg border px-3 py-2 text-left transition-colors cursor-pointer",
                    isCurrent
                      ? "border-accent bg-sky-500/12 text-fg"
                      : isReached
                      ? "border-border-main bg-surface text-fg"
                      : "border-transparent bg-surface/40 text-fg-muted hover:bg-surface"
                  )}
                >
                  <div className="flex items-center gap-3 min-w-0">
                    <span className="shrink-0 text-fg-secondary">{log.timestamp}</span>
                    <span className="truncate">{log.message}</span>
                  </div>
                  {log.status ? <StatusBadge status={log.status} /> : null}
                </button>
              );
            })}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
