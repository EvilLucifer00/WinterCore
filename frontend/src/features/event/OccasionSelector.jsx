"use client";

import { useState } from "react";
import { CheckCircle2, Heart, Music, Sparkles } from "lucide-react";
import { cn } from "@/lib/utils";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { ConfirmDialog } from "@/components/common/ConfirmDialog";

const OCCASION_ICONS = {
  wedding: Heart,
  carnival: Sparkles,
  concert: Music,
};

export function OccasionSelector({
  templates = [],
  selectedOccasion,
  hasExistingSelections,
  onSelectOccasion,
  onNext,
}) {
  const [pendingOccasion, setPendingOccasion] = useState(null);

  const handleCardClick = (tpl) => {
    if (tpl.id === selectedOccasion) return;
    if (hasExistingSelections) {
      setPendingOccasion(tpl);
      return;
    }
    onSelectOccasion(tpl);
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-semibold text-fg">Choose Event Occasion</h2>
        <p className="mt-1 text-sm text-fg-secondary">
          Your occasion determines the dynamic checklist, simulation behaviors, and baseline capacities.
        </p>
      </div>

      <div className="grid gap-4 md:grid-cols-3">
        {templates.map((tpl) => {
          const Icon = OCCASION_ICONS[tpl.id] || Music;
          const active = tpl.id === selectedOccasion;
          return (
            <button
              key={tpl.id}
              type="button"
              onClick={() => handleCardClick(tpl)}
              aria-pressed={active}
              className="text-left focus-visible:outline-2 focus-visible:outline-accent rounded-xl cursor-pointer"
            >
              <Card
                className={cn(
                  "h-full transition-colors duration-150",
                  active
                    ? "border-accent bg-sky-500/10 ring-1 ring-accent/40"
                    : "hover:border-slate-500"
                )}
              >
                <CardContent className="p-5 space-y-4">
                  <div className="flex items-center justify-between">
                    <span
                      className={cn(
                        "flex h-10 w-10 items-center justify-center rounded-lg border",
                        active
                          ? "border-sky-400/50 bg-sky-500/20 text-fg-secondary"
                          : "border-border-main bg-surface text-fg-secondary"
                      )}
                    >
                      <Icon className="h-5 w-5" />
                    </span>
                    {active ? (
                      <span className="inline-flex items-center gap-1 text-xs font-semibold text-fg-secondary">
                        <CheckCircle2 className="h-4 w-4" />
                        Selected
                      </span>
                    ) : null}
                  </div>
                  <div>
                    <h3 className="text-base font-semibold text-fg">{tpl.name}</h3>
                    <p className="mt-1.5 text-sm leading-relaxed text-fg-secondary">
                      {tpl.description}
                    </p>
                  </div>
                  <div className="border-t border-border-main pt-3 text-xs text-fg-secondary flex items-center justify-between">
                    <span>{tpl.categories?.length || 0} checklist categories</span>
                    <span>~{Number(tpl.default_attendees || 0).toLocaleString("en-IN")} guests</span>
                  </div>
                </CardContent>
              </Card>
            </button>
          );
        })}
      </div>

      <div className="flex justify-end">
        <Button onClick={onNext} disabled={!selectedOccasion}>
          Continue to Event Details
        </Button>
      </div>

      <ConfirmDialog
        open={Boolean(pendingOccasion)}
        onClose={() => setPendingOccasion(null)}
        title="Change event occasion?"
        description={`Switching to "${pendingOccasion?.name}" will clear incompatible checklist selections and custom arrangements from your current draft.`}
        confirmLabel="Switch Occasion"
        onConfirm={() => {
          if (pendingOccasion) onSelectOccasion(pendingOccasion);
        }}
      />
    </div>
  );
}
