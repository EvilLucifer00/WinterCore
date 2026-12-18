"use client";

import { useId } from "react";
import { ShieldCheck } from "lucide-react";
import { Input, Select } from "@/components/ui/input";

export function BackupResourceForm({
  arrangementLabel,
  primaryOptions = [],
  backup = {},
  onChange,
}) {
  const toggleId = useId();
  const enabled = Boolean(backup.backup_available);

  const update = (key, val) => {
    onChange({
      ...backup,
      [key]: val,
    });
  };

  return (
    <div className="rounded-xl border border-border-main bg-surface p-4 space-y-4">
      <div className="flex items-center justify-between">
        <label htmlFor={toggleId} className="flex items-center gap-2.5 text-sm font-semibold text-fg cursor-pointer">
          <input
            id={toggleId}
            type="checkbox"
            checked={enabled}
            onChange={(e) => update("backup_available", e.target.checked)}
            className="h-4 w-4 rounded border-border-main accent-accent"
          />
          <ShieldCheck className="h-4 w-4 text-fg-secondary" />
          <span>Backup available for {arrangementLabel}</span>
        </label>
      </div>

      {enabled ? (
        <div className="grid gap-3 pt-1 sm:grid-cols-2">
          <div className="space-y-1 sm:col-span-2">
            <label htmlFor={`${toggleId}-name`} className="text-xs font-medium text-fg-secondary">
              Backup resource name
            </label>
            <Input
              id={`${toggleId}-name`}
              placeholder="e.g. Indoor Auditorium Hall B"
              value={backup.backup_name || ""}
              onChange={(e) => update("backup_name", e.target.value)}
            />
          </div>

          <div className="space-y-1">
            <label htmlFor={`${toggleId}-qty`} className="text-xs font-medium text-fg-secondary">
              Available quantity
            </label>
            <Input
              id={`${toggleId}-qty`}
              type="number"
              min={0}
              value={backup.available_quantity ?? 1}
              onChange={(e) => update("available_quantity", Math.max(0, Number(e.target.value) || 0))}
            />
          </div>

          <div className="space-y-1">
            <label htmlFor={`${toggleId}-cap`} className="text-xs font-medium text-fg-secondary">
              Backup capacity
            </label>
            <Input
              id={`${toggleId}-cap`}
              type="number"
              min={0}
              value={backup.backup_capacity ?? 0}
              onChange={(e) => update("backup_capacity", Math.max(0, Number(e.target.value) || 0))}
            />
          </div>

          <div className="space-y-1">
            <label htmlFor={`${toggleId}-cost`} className="text-xs font-medium text-fg-secondary">
              Activation cost (INR)
            </label>
            <Input
              id={`${toggleId}-cost`}
              type="number"
              min={0}
              value={backup.activation_cost_inr ?? 0}
              onChange={(e) => update("activation_cost_inr", Math.max(0, Number(e.target.value) || 0))}
            />
          </div>

          <div className="space-y-1">
            <label htmlFor={`${toggleId}-time`} className="text-xs font-medium text-fg-secondary">
              Activation time (minutes)
            </label>
            <Input
              id={`${toggleId}-time`}
              type="number"
              min={0}
              value={backup.activation_time_minutes ?? 30}
              onChange={(e) =>
                update("activation_time_minutes", Math.max(0, Number(e.target.value) || 0))
              }
            />
          </div>

          <div className="space-y-1">
            <label htmlFor={`${toggleId}-status`} className="text-xs font-medium text-fg-secondary">
              Availability status
            </label>
            <Select
              id={`${toggleId}-status`}
              value={backup.availability_status || "standby"}
              onChange={(e) => update("availability_status", e.target.value)}
            >
              <option value="standby">Standby</option>
              <option value="confirmed">Confirmed Retainer</option>
              <option value="on_call">On Call</option>
              <option value="unavailable">Unavailable</option>
            </Select>
          </div>

          <div className="space-y-1">
            <label htmlFor={`${toggleId}-primary`} className="text-xs font-medium text-fg-secondary">
              Primary resource backed up
            </label>
            <Select
              id={`${toggleId}-primary`}
              value={backup.primary_resource_id || ""}
              onChange={(e) => update("primary_resource_id", e.target.value)}
            >
              {primaryOptions.map((opt) => (
                <option key={opt.id} value={opt.id}>
                  {opt.label}
                </option>
              ))}
            </Select>
          </div>
        </div>
      ) : null}
    </div>
  );
}
