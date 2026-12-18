import { CheckCircle2, Clock, Coins, ShieldCheck, XCircle } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { formatCurrency } from "@/utils/formatCurrency";
import { formatDuration } from "@/utils/formatDuration";
import { cn } from "@/lib/utils";

export function RecoveryPlanCard({ candidate, isSelected, onSelect }) {
  if (!candidate) return null;
  const feasible = Boolean(candidate.is_feasible);

  return (
    <Card
      onClick={() => onSelect?.(candidate.plan_id)}
      className={cn(
        "cursor-pointer transition-colors duration-150",
        isSelected
          ? feasible
            ? "border-emerald-400 ring-1 ring-emerald-400/40"
            : "border-red-400 ring-1 ring-red-400/30"
          : "hover:border-slate-500"
      )}
    >
      <CardHeader className="border-b border-border-main">
        <div className="flex items-start justify-between gap-2">
          <CardTitle className="text-sm">{candidate.title}</CardTitle>
          <Badge tone={feasible ? "healthy" : "failed"}>
            {feasible ? (
              <>
                <CheckCircle2 className="h-3 w-3" />
                Validated
              </>
            ) : (
              <>
                <XCircle className="h-3 w-3" />
                Rejected
              </>
            )}
          </Badge>
        </div>
      </CardHeader>
      <CardContent className="space-y-3 pt-4 text-xs">
        <div className="grid grid-cols-3 gap-2 rounded-lg border border-border-main bg-surface p-2.5">
          <div>
            <span className="flex items-center gap-1 text-fg-secondary">
              <Coins className="h-3 w-3 text-fg-secondary" />
              Cost
            </span>
            <p className="mt-0.5 font-semibold text-fg">
              {formatCurrency(candidate.estimated_cost_inr)}
            </p>
          </div>
          <div>
            <span className="flex items-center gap-1 text-fg-secondary">
              <Clock className="h-3 w-3 text-amber-400" />
              Activation
            </span>
            <p className="mt-0.5 font-semibold text-fg">
              {formatDuration(candidate.activation_time_minutes)}
            </p>
          </div>
          <div>
            <span className="text-fg-secondary">Post Impact</span>
            <p className={cn("mt-0.5 font-bold", feasible ? "text-emerald-400" : "text-red-400")}>
              {candidate.impact_score_after ?? "—"}/100
            </p>
          </div>
        </div>

        {candidate.actions?.length > 0 ? (
          <div className="space-y-1">
            <p className="font-semibold text-fg-secondary">Recovery Actions</p>
            <ul className="space-y-1">
              {candidate.actions.map((act, idx) => (
                <li
                  key={idx}
                  className="flex items-center gap-1.5 text-fg"
                >
                  <ShieldCheck className="h-3.5 w-3.5 shrink-0 text-fg-secondary" />
                  <span className="font-mono text-[11px]">{act.type.replace(/_/g, " ")}</span>
                  <span className="text-fg-secondary">→ {act.target}</span>
                </li>
              ))}
            </ul>
          </div>
        ) : null}

        {candidate.remaining_disruption ? (
          <p className="text-fg-secondary">
            <span className="font-semibold text-fg">Residual note:</span>{" "}
            {candidate.remaining_disruption}
          </p>
        ) : null}
      </CardContent>
    </Card>
  );
}
