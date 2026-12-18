import {
  AlertTriangle,
  Ban,
  CheckCircle2,
  CircleSlash,
  RefreshCw,
  ShieldAlert,
  XCircle,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { NODE_STATUS_META } from "@/constants/nodeStatus";

const ICONS = {
  healthy: CheckCircle2,
  warning: AlertTriangle,
  degraded: ShieldAlert,
  failed: XCircle,
  blocked: Ban,
  recovering: RefreshCw,
  inactive: CircleSlash,
};

export function StatusBadge({ status = "healthy", className, showIcon = true }) {
  const key = status?.toLowerCase?.() || "healthy";
  const meta = NODE_STATUS_META[key] || NODE_STATUS_META.healthy;
  const Icon = ICONS[key] || CheckCircle2;

  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium",
        meta.borderClass,
        meta.bgClass,
        meta.textClass,
        className
      )}
    >
      {showIcon ? <Icon className="h-3 w-3 shrink-0" /> : null}
      <span>{meta.label}</span>
    </span>
  );
}
