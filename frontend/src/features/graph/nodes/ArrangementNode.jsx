"use client";

import { memo } from "react";
import { Handle, Position } from "@xyflow/react";
import {
  Activity,
  Building2,
  Package,
  ShieldCheck,
  Truck,
  Wrench,
  Zap,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { NODE_STATUS_META } from "@/constants/nodeStatus";
import { StatusBadge } from "@/components/common/StatusBadge";

const TYPE_ICONS = {
  venue: Building2,
  infrastructure: Wrench,
  vendor: Truck,
  resource: Zap,
  activity: Activity,
  arrangement: Package,
};

function ArrangementNodeComponent({ data }) {
  const statusKey = data?.status || "healthy";
  const meta = NODE_STATUS_META[statusKey] || NODE_STATUS_META.healthy;
  const TypeIcon = TYPE_ICONS[data?.arrangementType] || Package;

  return (
    <div
      className={cn(
        "w-[210px] rounded-xl border-2 bg-card px-3 py-2.5 transition-[border-color,opacity] duration-150",
        meta.borderClass,
        data?.isSelected ? "ring-2 ring-accent ring-offset-2 ring-offset-main" : "",
        statusKey === "failed" ? "sf-pulse-failed" : "",
        data?.dimmed ? "opacity-30" : "opacity-100"
      )}
    >
      <Handle
        type="target"
        position={Position.Top}
        className="!h-2.5 !w-2.5 !border-main !bg-accent"
      />

      <div className="flex items-start justify-between gap-2">
        <div className="flex items-center gap-1.5 min-w-0">
          <TypeIcon className="h-3.5 w-3.5 shrink-0 text-fg-secondary" />
          <span className="truncate text-xs font-semibold text-fg">
            {data?.label}
          </span>
        </div>
        {data?.isRecovered ? (
          <ShieldCheck className="h-4 w-4 shrink-0 text-sky-400" title="Backup activated" />
        ) : null}
      </div>

      <div className="mt-2.5 flex items-center justify-between gap-1.5">
        <StatusBadge status={statusKey} className="px-2 py-0.5 text-[10px]" />
        <span className="rounded bg-surface px-1.5 py-0.5 font-mono text-[10px] uppercase text-fg-secondary border border-border-main">
          {data?.priority || "med"}
        </span>
      </div>

      <Handle
        type="source"
        position={Position.Bottom}
        className="!h-2.5 !w-2.5 !border-main !bg-accent"
      />
    </div>
  );
}

export const ArrangementNode = memo(ArrangementNodeComponent);
