import { AlertTriangle, Inbox, Loader2, RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/button";

export function LoadingSpinner({ label = "Loading operational data..." }) {
  return (
    <div className="flex flex-col items-center justify-center gap-3 py-14 text-center">
      <Loader2 className="h-7 w-7 animate-spin text-fg-secondary" />
      <p className="text-sm text-fg-secondary">{label}</p>
    </div>
  );
}

export function EmptyState({ title = "Nothing to display", description, action }) {
  return (
    <div className="flex flex-col items-center justify-center gap-3 rounded-xl border border-dashed border-border-main bg-surface p-10 text-center">
      <Inbox className="h-8 w-8 text-fg-secondary" />
      <div>
        <p className="text-sm font-semibold text-fg">{title}</p>
        {description ? <p className="mt-1 text-xs text-fg-secondary">{description}</p> : null}
      </div>
      {action}
    </div>
  );
}

export function ErrorState({
  title = "Backend unavailable",
  description = "Could not load data from the simulation service.",
  onRetry,
}) {
  return (
    <div
      role="alert"
      className="flex flex-col items-center justify-center gap-3 rounded-xl border border-red-500/40 bg-red-500/10 p-8 text-center"
    >
      <AlertTriangle className="h-8 w-8 text-red-400" />
      <div>
        <p className="text-sm font-semibold text-fg">{title}</p>
        <p className="mt-1 text-xs text-red-200/80">{description}</p>
      </div>
      {onRetry ? (
        <Button variant="secondary" size="sm" onClick={onRetry}>
          <RefreshCw className="h-3.5 w-3.5" />
          Retry
        </Button>
      ) : null}
    </div>
  );
}
