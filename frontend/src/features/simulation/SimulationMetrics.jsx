import { getSeverityFromScore } from "@/constants/nodeStatus";
import { cn } from "@/lib/utils";

export function SimulationMetrics({
  arrangementsCount = 0,
  dependenciesCount = 0,
  affectedNodesCount = 0,
  impactScore = 0,
}) {
  const sev = getSeverityFromScore(impactScore);

  const items = [
    {
      label: "Arrangements",
      value: arrangementsCount,
      accent: "text-fg",
    },
    {
      label: "Dependencies",
      value: dependenciesCount,
      accent: "text-fg",
    },
    {
      label: "Affected nodes",
      value: affectedNodesCount,
      accent: affectedNodesCount > 0 ? "text-red-400" : "text-emerald-400",
    },
    {
      label: "Impact score",
      value: impactScore,
      unit: "/100",
      sub: impactScore > 0 ? sev.label : "Baseline",
      accent: impactScore > 0 ? sev.color : "text-emerald-400",
    },
  ];

  return (
    <div className="grid grid-cols-2 divide-y rounded-xl border border-border-main bg-card sm:grid-cols-4 sm:divide-x sm:divide-y-0 divide-border-main">
      {items.map((item) => (
        <div key={item.label} className="px-5 py-3.5">
          <p className="text-xs font-medium text-fg-secondary">{item.label}</p>
          <div className="mt-1 flex items-baseline gap-1.5 tabular-nums">
            <span className={cn("text-2xl font-semibold tracking-tight", item.accent)}>
              {item.value}
            </span>
            {item.unit ? (
              <span className="text-xs text-fg-secondary">{item.unit}</span>
            ) : null}
            {item.sub ? (
              <span className="ml-1 text-xs font-medium text-fg-secondary">· {item.sub}</span>
            ) : null}
          </div>
        </div>
      ))}
    </div>
  );
}
