"use client";

import { Check } from "lucide-react";
import { cn } from "@/lib/utils";

const STEPS = [
  { id: 1, label: "Occasion" },
  { id: 2, label: "Event Details" },
  { id: 3, label: "Arrangements" },
  { id: 4, label: "Resources & Backups" },
  { id: 5, label: "Review" },
];

export function WizardStepper({ currentStep, onStepClick }) {
  return (
    <nav aria-label="Event creation progress" className="w-full">
      <ol className="grid grid-cols-2 gap-2 sm:grid-cols-5">
        {STEPS.map((step) => {
          const isDone = step.id < currentStep;
          const isCurrent = step.id === currentStep;
          return (
            <li key={step.id} aria-current={isCurrent ? "step" : undefined}>
              <button
                type="button"
                onClick={() => step.id <= currentStep && onStepClick?.(step.id)}
                disabled={step.id > currentStep}
                className={cn(
                  "flex w-full items-center gap-2.5 rounded-xl border px-3 py-2.5 text-left text-xs font-medium transition-colors cursor-pointer disabled:cursor-not-allowed",
                  isCurrent
                    ? "border-accent bg-sky-500/12 text-fg"
                    : isDone
                    ? "border-emerald-500/40 bg-emerald-500/10 text-emerald-300 hover:bg-emerald-500/15"
                    : "border-border-main bg-surface text-fg-secondary opacity-65"
                )}
              >
                <span
                  className={cn(
                    "flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-[11px] font-semibold",
                    isCurrent
                      ? "bg-accent text-main"
                      : isDone
                      ? "bg-emerald-500 text-main"
                      : "bg-card text-fg-secondary"
                  )}
                >
                  {isDone ? <Check className="h-3.5 w-3.5" /> : step.id}
                </span>
                <span className="truncate">{step.label}</span>
              </button>
            </li>
          );
        })}
      </ol>
    </nav>
  );
}
