import { AlertOctagon, XCircle } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { formatCurrency } from "@/utils/formatCurrency";

export function ConstraintViolationCard({ candidate }) {
  if (!candidate || candidate.is_feasible) return null;

  return (
    <Card className="border-red-500/45 bg-red-500/5">
      <CardHeader className="border-b border-red-500/25">
        <CardTitle className="flex items-center gap-2 text-sm text-red-300">
          <XCircle className="h-4 w-4" />
          Rejected Candidate: {candidate.title}
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-3 pt-4 text-xs">
        {candidate.violations?.length > 0 ? (
          <div className="overflow-x-auto rounded-lg border border-border-main bg-surface">
            <table className="w-full text-left">
              <thead className="border-b border-border-main text-xs font-medium text-fg-secondary">
                <tr>
                  <th className="px-3 py-2">Constraint</th>
                  <th className="px-3 py-2 text-right">Required</th>
                  <th className="px-3 py-2 text-right">Available</th>
                  <th className="px-3 py-2 text-right">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border-main">
                {candidate.violations.map((v) => {
                  const isCurrency = v.unit === "INR";
                  const fmt = (val) =>
                    isCurrency ? formatCurrency(val) : `${Number(val).toLocaleString("en-IN")} ${v.unit || ""}`;
                  const failed = (v.shortage || 0) > 0;
                  return (
                    <tr key={v.type}>
                      <td className="px-3 py-2 font-medium text-fg">{v.type}</td>
                      <td className="px-3 py-2 text-right font-mono tabular-nums text-fg">{fmt(v.required)}</td>
                      <td className="px-3 py-2 text-right font-mono tabular-nums text-fg-secondary">{fmt(v.available)}</td>
                      <td className="px-3 py-2 text-right font-semibold tabular-nums">
                        {failed ? (
                          <span className="text-red-400">Short by {fmt(v.shortage)}</span>
                        ) : (
                          <span className="text-emerald-400">Within limit</span>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        ) : null}

        {candidate.rejection_reason ? (
          <div className="flex items-start gap-2 rounded-lg border border-red-500/30 bg-red-500/10 p-3 text-red-200">
            <AlertOctagon className="h-4 w-4 shrink-0 text-red-400 mt-0.5" />
            <div>
              <span className="font-semibold">Reason for rejection: </span>
              {candidate.rejection_reason}
            </div>
          </div>
        ) : null}
      </CardContent>
    </Card>
  );
}
