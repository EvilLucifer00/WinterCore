import { Wallet } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { formatCurrency } from "@/utils/formatCurrency";
import { cn } from "@/lib/utils";

export function BudgetSummary({ totalBudget = 0, emergencyBudget = 0, arrangementsConfig = {} }) {
  const configuredExpenditure = Object.values(arrangementsConfig)
    .filter((a) => a.selected)
    .reduce((sum, item) => {
      const attrs = item.attributes || {};
      const booking = Number(attrs.booking_cost_inr || 0);
      const stockCost = Number(attrs.stock || 0) * Number(attrs.unit_cost_inr || 0);
      return sum + booking + stockCost;
    }, 0);

  const unallocated = Number(totalBudget) - configuredExpenditure - Number(emergencyBudget);
  const overBudget = unallocated < 0;

  return (
    <Card>
      <CardHeader className="border-b border-border-main">
        <CardTitle className="flex items-center gap-2 text-sm">
          <Wallet className="h-4 w-4 text-fg-secondary" />
          Budget Allocation Summary
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-3.5 pt-4 text-sm">
        <div className="flex items-center justify-between">
          <span className="text-fg-secondary">Total event budget</span>
          <span className="font-semibold text-fg">{formatCurrency(totalBudget)}</span>
        </div>
        <div className="flex items-center justify-between">
          <span className="text-fg-secondary">Configured expenditure</span>
          <span className="font-semibold text-fg-secondary">
            {formatCurrency(configuredExpenditure)}
          </span>
        </div>
        <div className="flex items-center justify-between">
          <span className="text-fg-secondary">Emergency reserve</span>
          <span className="font-semibold text-accent-ai">{formatCurrency(emergencyBudget)}</span>
        </div>
        <div className="border-t border-border-main pt-2.5 flex items-center justify-between">
          <span className="font-medium text-fg">Unallocated budget</span>
          <span
            className={cn(
              "font-bold",
              overBudget ? "text-red-400" : "text-emerald-400"
            )}
          >
            {formatCurrency(unallocated)}
          </span>
        </div>

        <Progress
          value={configuredExpenditure + Number(emergencyBudget)}
          max={Math.max(1, Number(totalBudget))}
          barClassName={overBudget ? "bg-red-500" : "bg-accent"}
        />
        {overBudget ? (
          <p className="text-xs text-red-400">
            Configured expenditure + reserve exceeds total budget by {formatCurrency(Math.abs(unallocated))}.
          </p>
        ) : null}
      </CardContent>
    </Card>
  );
}
