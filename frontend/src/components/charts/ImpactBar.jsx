import { cn } from "@/lib/utils";
import { getSeverityFromScore } from "@/constants/nodeStatus";

export function ImpactBar({
  score = 0,
  label = "Operational Impact",
  showScore = true,
  size = "default",
  className,
}) {
  const safe = Math.max(0, Math.min(100, Number(score) || 0));
  const sev = getSeverityFromScore(safe);
  const fillColor =
    safe >= 75
      ? "bg-red-500"
      : safe >= 50
      ? "bg-orange-500"
      : safe >= 25
      ? "bg-amber-500"
      : "bg-emerald-500";
  const isLarge = size === "lg";

  return (
    <div className={cn(isLarge ? "space-y-2" : "space-y-1.5", className)}>
      <div className={cn("flex items-center justify-between", isLarge ? "text-[13px]" : "text-xs")}>
        <span className="text-fg-secondary">{label}</span>
        {showScore ? (
          <span className={cn("font-semibold", sev.color)}>
            {safe}/100 · {sev.label}
          </span>
        ) : null}
      </div>
      <div
        className={cn(
          "w-full overflow-hidden rounded-full border border-border-main bg-surface",
          isLarge ? "h-2.5" : "h-2.5"
        )}
      >
        <div
          className={cn("h-full rounded-full transition-all duration-500", fillColor)}
          style={{ width: `${safe}%` }}
        />
      </div>
    </div>
  );
}
