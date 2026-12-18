import { cn } from "@/lib/utils";

export function Progress({ value = 0, max = 100, barClassName, className }) {
  const pct = Math.max(0, Math.min(100, (Number(value) / Math.max(1, Number(max))) * 100));
  return (
    <div
      role="progressbar"
      aria-valuenow={Math.round(pct)}
      aria-valuemin={0}
      aria-valuemax={100}
      className={cn("h-2 w-full overflow-hidden rounded-full bg-surface border border-border-main", className)}
    >
      <div
        className={cn("h-full rounded-full bg-accent transition-all duration-300", barClassName)}
        style={{ width: `${pct}%` }}
      />
    </div>
  );
}

export function Skeleton({ className }) {
  return <div className={cn("animate-pulse rounded-lg bg-elevated", className)} />;
}

export function Separator({ className }) {
  return <div role="separator" className={cn("h-px w-full bg-border-main", className)} />;
}
