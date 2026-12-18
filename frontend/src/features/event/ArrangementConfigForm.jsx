"use client";

import { useMemo } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Select } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { DynamicFieldRenderer } from "./DynamicFieldRenderer";
import { BackupResourceForm } from "./BackupResourceForm";
import { BudgetSummary } from "./BudgetSummary";
import { cn } from "@/lib/utils";

export function ArrangementConfigForm({
  template,
  eventDetails,
  arrangementsConfig,
  customArrangements = [],
  activeArrangementId,
  onSelectActive,
  onUpdateArrangement,
  onBack,
  onNext,
}) {
  const templateMap = useMemo(() => {
    const map = {};
    (template?.categories || []).forEach((cat) => {
      cat.arrangements.forEach((a) => {
        map[a.id] = a;
      });
    });
    customArrangements.forEach((c) => {
      map[c.id] = c;
    });
    return map;
  }, [template, customArrangements]);

  const selectedItems = Object.values(arrangementsConfig).filter((a) => a.selected);
  const currentId =
    activeArrangementId && arrangementsConfig[activeArrangementId]?.selected
      ? activeArrangementId
      : selectedItems[0]?.id;
  const currentItem = currentId ? arrangementsConfig[currentId] : null;
  const currentMeta = currentId ? templateMap[currentId] : null;

  const fields = currentMeta?.fields || currentItem?.fields || [];

  const handleFieldChange = (fieldName, value) => {
    if (!currentId) return;
    if (typeof value === "number" && value < 0) return;
    onUpdateArrangement(currentId, {
      ...(fieldName === "quantity" ? { quantity: value } : {}),
      attributes: { [fieldName]: value },
    });
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-semibold text-fg">
          Configure Capacities, Costs & Backup Resources
        </h2>
        <p className="mt-1 text-sm text-fg-secondary">
          Fields adapt dynamically from the occasion template. Configure contingency backups for critical nodes.
        </p>
      </div>

      <div className="grid gap-5 lg:grid-cols-12">
        {/* Arrangement selector list */}
        <Card className="lg:col-span-4 h-fit">
          <CardHeader className="border-b border-border-main">
            <CardTitle className="text-sm">Selected Arrangements ({selectedItems.length})</CardTitle>
          </CardHeader>
          <CardContent className="p-2 space-y-1 max-h-[520px] overflow-y-auto">
            {selectedItems.map((item) => {
              const active = item.id === currentId;
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => onSelectActive(item.id)}
                  className={cn(
                    "flex w-full items-center justify-between rounded-lg px-3 py-2.5 text-left text-xs transition-colors cursor-pointer",
                    active
                      ? "bg-sky-500/15 border border-sky-500/40 text-fg"
                      : "border border-transparent text-fg-secondary hover:bg-surface hover:text-fg"
                  )}
                >
                  <span className="font-medium truncate">{item.label}</span>
                  {item.backup?.backup_available ? (
                    <Badge tone="healthy">Backup</Badge>
                  ) : null}
                </button>
              );
            })}
          </CardContent>
        </Card>

        {/* Active configuration form */}
        <div className="lg:col-span-5 space-y-5">
          {currentItem ? (
            <Card>
              <CardHeader className="border-b border-border-main">
                <div className="flex items-center justify-between">
                  <CardTitle className="text-base">{currentItem.label}</CardTitle>
                  <Badge tone="ice">{currentItem.category}</Badge>
                </div>
              </CardHeader>
              <CardContent className="space-y-4 pt-4">
                <div className="space-y-1.5">
                  <label htmlFor="arr-priority" className="text-xs font-medium text-fg">
                    Operational Priority
                  </label>
                  <Select
                    id="arr-priority"
                    value={currentItem.priority || "medium"}
                    onChange={(e) =>
                      onUpdateArrangement(currentItem.id, { priority: e.target.value })
                    }
                  >
                    <option value="critical">Critical</option>
                    <option value="high">High</option>
                    <option value="medium">Medium</option>
                    <option value="low">Low</option>
                  </Select>
                </div>

                {fields.map((field) => {
                  const val = currentItem.attributes?.[field.name];
                  const invalid =
                    field.required && (val === undefined || val === null || val === "");
                  const negative = typeof val === "number" && field.min !== undefined && val < field.min;
                  const errorMsg = invalid
                    ? `${field.label} is required.`
                    : negative
                    ? `${field.label} must be at least ${field.min}.`
                    : null;

                  return (
                    <DynamicFieldRenderer
                      key={`${currentItem.id}-${field.name}`}
                      field={field}
                      value={val}
                      error={errorMsg}
                      onChange={handleFieldChange}
                    />
                  );
                })}

                <BackupResourceForm
                  arrangementLabel={currentItem.label}
                  primaryOptions={selectedItems.map((i) => ({ id: i.id, label: i.label }))}
                  backup={currentItem.backup}
                  onChange={(nextBackup) =>
                    onUpdateArrangement(currentItem.id, { backup: nextBackup })
                  }
                />
              </CardContent>
            </Card>
          ) : null}
        </div>

        {/* Real-time Budget Summary */}
        <div className="lg:col-span-3">
          <BudgetSummary
            totalBudget={eventDetails.budget_inr}
            emergencyBudget={eventDetails.emergency_budget_inr}
            arrangementsConfig={arrangementsConfig}
          />
        </div>
      </div>

      <div className="flex items-center justify-between">
        <Button variant="secondary" onClick={onBack}>
          Back
        </Button>
        <Button onClick={onNext}>Review Configuration</Button>
      </div>
    </div>
  );
}
