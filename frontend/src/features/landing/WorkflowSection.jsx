const STAGES = [
  { title: "Configure Event", detail: "Select occasion, checklist, and backup reserves." },
  { title: "Review Graph", detail: "Inspect Dagre layout and validate dependencies." },
  { title: "Simulate Failure", detail: "Trigger disruptions and replay cascade logs." },
  { title: "Validate Recovery", detail: "Compare outcomes and export preventive report." },
];

export function WorkflowSection() {
  return (
    <section className="w-full px-6 pb-16 pt-4 md:px-10 lg:px-14">
      <div className="overflow-hidden rounded-xl border border-border-main bg-surface">
        <div className="border-b border-border-main px-5 py-3.5">
          <h2 className="font-display text-base font-semibold text-fg">
            Command Workflow
          </h2>
        </div>
        <div className="grid divide-y sm:grid-cols-2 lg:grid-cols-4 sm:divide-x sm:divide-y-0 divide-border-main">
          {STAGES.map((item) => (
            <div key={item.title} className="p-4">
              <h3 className="text-sm font-semibold text-fg">{item.title}</h3>
              <p className="mt-1 text-xs leading-relaxed text-fg-secondary">{item.detail}</p>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
