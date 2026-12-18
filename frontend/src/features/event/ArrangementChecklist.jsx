"use client";

import { useState } from "react";
import {
  AlertCircle,
  ChevronDown,
  ChevronRight,
  Link2,
  Plus,
  Settings2,
} from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { CustomArrangementForm } from "./CustomArrangementForm";
import { cn } from "@/lib/utils";

function isIncomplete(config, templateArr) {
  if (!config?.selected) return false;
  const fields = templateArr?.fields || config?.fields || [];
  return fields.some((f) => {
    if (!f.required) return false;
    const val = config.attributes?.[f.name];
    return val === undefined || val === null || val === "";
  });
}

export function ArrangementChecklist({
  template,
  arrangementsConfig,
  customArrangements = [],
  onToggle,
  onQuantityChange,
  onConfigure,
  onAddCustom,
  onBack,
  onNext,
}) {
  const categories = template?.categories || [];
  const [expanded, setExpanded] = useState(() =>
    Object.fromEntries(categories.map((c) => [c.id, true]))
  );
  const [customModalOpen, setCustomModalOpen] = useState(false);

  const toggleCategory = (catId) => {
    setExpanded((prev) => ({ ...prev, [catId]: !prev[catId] }));
  };

  const selectedCount = Object.values(arrangementsConfig).filter((a) => a.selected).length;

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-xl font-semibold text-fg">
            Dynamic Arrangement Checklist ({template?.name})
          </h2>
          <p className="mt-1 text-sm text-fg-secondary">
            Select operational facilities, adjust quantities, and inspect upstream dependencies.
          </p>
        </div>
        <div className="flex items-center gap-2.5">
          <Badge tone="ice">{selectedCount} selected</Badge>
          <Button variant="secondary" size="sm" onClick={() => setCustomModalOpen(true)}>
            <Plus className="h-3.5 w-3.5" />
            Add Custom Arrangement
          </Button>
        </div>
      </div>

      <div className="space-y-3">
        {categories.map((cat) => {
          const isOpen = expanded[cat.id] ?? true;
          const items = [
            ...cat.arrangements,
            ...customArrangements.filter((c) => c.category === cat.id),
          ];
          const catSelected = items.filter((a) => arrangementsConfig[a.id]?.selected).length;

          return (
            <Card key={cat.id} className="overflow-hidden">
              <button
                type="button"
                aria-expanded={isOpen}
                onClick={() => toggleCategory(cat.id)}
                className="flex w-full items-center justify-between bg-surface px-5 py-3.5 text-left hover:bg-card-hover cursor-pointer"
              >
                <div className="flex items-center gap-2.5">
                  {isOpen ? (
                    <ChevronDown className="h-4 w-4 text-fg-secondary" />
                  ) : (
                    <ChevronRight className="h-4 w-4 text-fg-secondary" />
                  )}
                  <span className="font-semibold text-sm text-fg">{cat.label}</span>
                </div>
                <span className="text-xs text-fg-secondary">
                  {catSelected}/{items.length} active
                </span>
              </button>

              {isOpen ? (
                <CardContent className="divide-y divide-border-main p-0">
                  {items.map((arr) => {
                    const cfg = arrangementsConfig[arr.id] || { selected: false, quantity: 1 };
                    const incomplete = isIncomplete(cfg, arr);
                    const deps = cfg.depends_on || arr.depends_on || [];

                    return (
                      <div
                        key={arr.id}
                        className={cn(
                          "flex flex-col gap-3 px-5 py-3.5 sm:flex-row sm:items-center sm:justify-between",
                          cfg.selected ? "bg-card" : "bg-card/50 opacity-75"
                        )}
                      >
                        <div className="flex items-start gap-3">
                          <input
                            id={`chk-${arr.id}`}
                            type="checkbox"
                            checked={Boolean(cfg.selected)}
                            onChange={() => onToggle(arr.id)}
                            className="mt-1 h-4 w-4 rounded border-border-main bg-surface accent-accent cursor-pointer"
                          />
                          <div>
                            <label
                              htmlFor={`chk-${arr.id}`}
                              className="flex flex-wrap items-center gap-2 text-sm font-medium text-fg cursor-pointer"
                            >
                              <span>{arr.label}</span>
                              <Badge
                                tone={
                                  arr.priority === "critical"
                                    ? "failed"
                                    : arr.priority === "high"
                                    ? "warning"
                                    : "default"
                                }
                              >
                                {arr.priority || "medium"}
                              </Badge>
                              {incomplete ? (
                                <Badge tone="warning">
                                  <AlertCircle className="h-3 w-3" />
                                  Needs config
                                </Badge>
                              ) : null}
                            </label>
                            {deps.length > 0 ? (
                              <p className="mt-1 flex flex-wrap items-center gap-1.5 text-xs text-fg-secondary">
                                <Link2 className="h-3 w-3 text-fg-secondary" />
                                <span>Depends on:</span>
                                {deps.map((d) => (
                                  <span
                                    key={d}
                                    className="rounded bg-surface px-1.5 py-0.5 font-mono text-[11px] text-sky-300 border border-border-main"
                                  >
                                    {d}
                                  </span>
                                ))}
                              </p>
                            ) : null}
                          </div>
                        </div>

                        <div className="flex items-center gap-2.5 pl-7 sm:pl-0">
                          <div className="flex items-center rounded-lg border border-border-main bg-surface">
                            <button
                              type="button"
                              aria-label={`Decrease ${arr.label} quantity`}
                              disabled={!cfg.selected}
                              onClick={() => onQuantityChange(arr.id, (cfg.quantity || 1) - 1)}
                              className="px-2.5 py-1 text-xs text-fg-secondary hover:text-fg disabled:opacity-40 cursor-pointer"
                            >
                              -
                            </button>
                            <span className="min-w-8 text-center font-mono text-xs text-fg">
                              {cfg.quantity || 1}
                            </span>
                            <button
                              type="button"
                              aria-label={`Increase ${arr.label} quantity`}
                              disabled={!cfg.selected}
                              onClick={() => onQuantityChange(arr.id, (cfg.quantity || 1) + 1)}
                              className="px-2.5 py-1 text-xs text-fg-secondary hover:text-fg disabled:opacity-40 cursor-pointer"
                            >
                              +
                            </button>
                          </div>

                          <Button
                            variant="secondary"
                            size="sm"
                            disabled={!cfg.selected}
                            onClick={() => onConfigure(arr.id)}
                          >
                            <Settings2 className="h-3.5 w-3.5" />
                            Configure
                          </Button>
                        </div>
                      </div>
                    );
                  })}
                </CardContent>
              ) : null}
            </Card>
          );
        })}

        {customArrangements.filter((c) => c.category === "custom").length > 0 ? (
          <Card>
            <div className="bg-surface px-5 py-3 text-sm font-semibold text-fg border-b border-border-main">
              Custom Arrangements
            </div>
            <CardContent className="divide-y divide-border-main p-0">
              {customArrangements
                .filter((c) => c.category === "custom")
                .map((arr) => {
                  const cfg = arrangementsConfig[arr.id];
                  return (
                    <div key={arr.id} className="flex items-center justify-between px-5 py-3.5">
                      <div className="flex items-center gap-3">
                        <input
                          type="checkbox"
                          checked={Boolean(cfg?.selected)}
                          onChange={() => onToggle(arr.id)}
                          className="h-4 w-4 accent-accent"
                        />
                        <span className="text-sm font-medium text-fg">{arr.label}</span>
                        <Badge tone="ai">{arr.behaviour}</Badge>
                      </div>
                      <Button variant="secondary" size="sm" onClick={() => onConfigure(arr.id)}>
                        <Settings2 className="h-3.5 w-3.5" />
                        Configure
                      </Button>
                    </div>
                  );
                })}
            </CardContent>
          </Card>
        ) : null}
      </div>

      <div className="flex items-center justify-between">
        <Button variant="secondary" onClick={onBack}>
          Back
        </Button>
        <Button onClick={onNext} disabled={selectedCount === 0}>
          Configure Resources & Backups
        </Button>
      </div>

      <CustomArrangementForm
        open={customModalOpen}
        onClose={() => setCustomModalOpen(false)}
        categories={categories}
        onAdd={onAddCustom}
      />
    </div>
  );
}
