const CAPABILITIES = [
  {
    name: "Dynamic event modeling",
    detail: "Generate occasion-specific checklists, capacities, costs, and backup retainers from backend templates.",
  },
  {
    name: "Cascading failure analysis",
    detail: "Trace how a single vendor cancellation, venue closure, or grid trip propagates through dependent arrangements.",
  },
  {
    name: "Constraint-checked AI recovery",
    detail: "Inspect why naive backups fail capacity or budget limits before validating feasible contingency plans.",
  },
  {
    name: "Preventive assessment report",
    detail: "Export pre-event checklists, required contingency reserves, and before-and-after impact deltas.",
  },
];

export function FeatureSection() {
  return (
    <section className="w-full px-6 py-10 md:px-10 lg:px-14">
      <div className="grid gap-8 border-t border-border-main pt-10 lg:grid-cols-12">
        <div className="lg:col-span-4 space-y-2">
          <h2 className="font-display text-2xl font-bold tracking-[-0.02em] text-fg">
            Operational resilience, modeled before event day
          </h2>
          <p className="text-sm leading-relaxed text-fg-secondary">
            Built for winter celebrations where weather, power, and vendor bottlenecks compound quickly.
          </p>
        </div>

        <div className="lg:col-span-8 divide-y divide-border-main rounded-xl border border-border-main bg-card">
          {CAPABILITIES.map((cap) => (
            <div
              key={cap.name}
              className="grid gap-2 p-4 sm:grid-cols-12 sm:items-baseline"
            >
              <h3 className="sm:col-span-5 text-sm font-semibold text-fg">
                {cap.name}
              </h3>
              <p className="sm:col-span-7 text-sm text-fg-secondary">{cap.detail}</p>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
