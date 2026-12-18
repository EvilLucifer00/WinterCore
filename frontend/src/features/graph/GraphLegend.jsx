import { NODE_STATUS_META } from "@/constants/nodeStatus";
import { cn } from "@/lib/utils";

const LEGEND_KEYS = [
  "healthy",
  "warning",
  "degraded",
  "failed",
  "blocked",
  "recovering",
  "inactive",
];

export function GraphLegend({ className }) {
  return (
    <div
      className={cn(
        "flex flex-wrap items-center gap-3 rounded-xl border border-border-main bg-surface px-3.5 py-2 text-xs",
        className
      )}
    >
      <span className="font-semibold text-fg-secondary">Legend:</span>
      {LEGEND_KEYS.map((key) => {
        const meta = NODE_STATUS_META[key];
        return (
          <span key={key} className="inline-flex items-center gap-1.5 text-fg">
            <span
              className={cn(
                "h-2.5 w-2.5 rounded-sm border-2",
                meta.borderClass,
                meta.bgClass
              )}
            />
            <span className="text-fg-secondary">{meta.label}</span>
          </span>
        );
      })}
    </div>
  );
}
