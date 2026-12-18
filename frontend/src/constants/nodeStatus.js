export const NODE_STATUS_META = {
  healthy: {
    label: "Healthy",
    borderClass: "border-emerald-500/80",
    bgClass: "bg-emerald-500/12",
    textClass: "text-emerald-400",
    dotClass: "bg-emerald-400",
    ringClass: "ring-emerald-500/30",
    stroke: "#22C55E",
    dashed: false,
  },
  warning: {
    label: "Warning",
    borderClass: "border-amber-500/80",
    bgClass: "bg-amber-500/12",
    textClass: "text-amber-400",
    dotClass: "bg-amber-400",
    ringClass: "ring-amber-500/30",
    stroke: "#F59E0B",
    dashed: false,
  },
  degraded: {
    label: "Degraded",
    borderClass: "border-orange-500/80",
    bgClass: "bg-orange-500/12",
    textClass: "text-orange-400",
    dotClass: "bg-orange-400",
    ringClass: "ring-orange-500/30",
    stroke: "#F97316",
    dashed: false,
  },
  failed: {
    label: "Failed",
    borderClass: "border-red-500",
    bgClass: "bg-red-500/18",
    textClass: "text-red-400",
    dotClass: "bg-red-500",
    ringClass: "ring-red-500/40",
    stroke: "#EF4444",
    dashed: false,
  },
  blocked: {
    label: "Blocked",
    borderClass: "border-red-500 border-dashed",
    bgClass: "bg-red-500/12",
    textClass: "text-red-300",
    dotClass: "bg-red-400",
    ringClass: "ring-red-500/30",
    stroke: "#EF4444",
    dashed: true,
  },
  recovering: {
    label: "Recovering",
    borderClass: "border-sky-400",
    bgClass: "bg-sky-500/15",
    textClass: "text-sky-300",
    dotClass: "bg-sky-400",
    ringClass: "ring-sky-400/35",
    stroke: "var(--accent)",
    dashed: false,
  },
  inactive: {
    label: "Inactive",
    borderClass: "border-slate-500/70",
    bgClass: "bg-slate-500/12",
    textClass: "text-slate-400",
    dotClass: "bg-slate-400",
    ringClass: "ring-slate-500/20",
    stroke: "var(--text-muted)",
    dashed: false,
  },
};

export function getSeverityFromScore(score) {
  if (score >= 75) return { label: "Critical", color: "text-red-400", bg: "bg-red-500/15 border-red-500/40" };
  if (score >= 50) return { label: "High", color: "text-orange-400", bg: "bg-orange-500/15 border-orange-500/40" };
  if (score >= 25) return { label: "Moderate", color: "text-amber-400", bg: "bg-amber-500/15 border-amber-500/40" };
  return { label: "Low", color: "text-emerald-400", bg: "bg-emerald-500/15 border-emerald-500/40" };
}
