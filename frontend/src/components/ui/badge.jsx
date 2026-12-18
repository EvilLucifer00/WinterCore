import { cn } from "@/lib/utils";

const TONES = {
  default: "border-border-main bg-surface text-fg-secondary",
  ice: "border-sky-500/40 bg-sky-500/15 text-sky-300",
  ai: "border-violet-500/40 bg-violet-500/15 text-violet-300",
  healthy: "border-emerald-500/40 bg-emerald-500/15 text-emerald-300",
  warning: "border-amber-500/40 bg-amber-500/15 text-amber-300",
  degraded: "border-orange-500/40 bg-orange-500/15 text-orange-300",
  failed: "border-red-500/40 bg-red-500/15 text-red-300",
};

export function Badge({ children, tone = "default", className }) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-medium",
        TONES[tone] || TONES.default,
        className
      )}
    >
      {children}
    </span>
  );
}
