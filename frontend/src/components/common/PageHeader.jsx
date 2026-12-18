import { cn } from "@/lib/utils";

export function PageHeader({ title, description, badge, actions, className }) {
  return (
    <div
      className={cn(
        "flex flex-col gap-3 border-b border-border-main pb-4 sm:flex-row sm:items-center sm:justify-between",
        className
      )}
    >
      <div>
        <div className="flex flex-wrap items-center gap-2.5">
          <h1 className="font-display text-2xl font-semibold tracking-[-0.02em] text-fg">
            {title}
          </h1>
          {badge}
        </div>
        {description ? (
          <p className="mt-1 text-sm text-fg-secondary">{description}</p>
        ) : null}
      </div>
      {actions ? <div className="flex flex-wrap items-center gap-2.5">{actions}</div> : null}
    </div>
  );
}
