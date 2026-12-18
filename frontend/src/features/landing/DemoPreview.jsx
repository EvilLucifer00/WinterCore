"use client";

import Link from "next/link";
import { ArrowRight, CheckCircle2, XCircle } from "lucide-react";
import { StatusBadge } from "@/components/common/StatusBadge";
import { ImpactBar } from "@/components/charts/ImpactBar";
import { Button } from "@/components/ui/button";
import { ROUTES } from "@/constants/routes";

export function DemoPreview() {
  return (
    <section data-ui className="w-full px-6 py-14 md:px-10 md:py-16 lg:px-14">
      <div className="grid overflow-hidden rounded-xl border border-border-main bg-card lg:grid-cols-12 lg:divide-x divide-y lg:divide-y-0 divide-border-main">
        {/* Left: Cascade Snapshot */}
        <div className="lg:col-span-7 flex flex-col justify-between">
          <div className="flex items-center justify-between gap-4 border-b border-border-main bg-surface px-5 py-4 md:px-6">
            <div>
              <h2 className="text-base font-semibold text-fg">
                Winter Solstice Music Festival
              </h2>
              <p className="mt-0.5 text-[13px] text-fg-secondary">
                Outdoor Venue Unavailable · 5,000 attendees
              </p>
            </div>
            <StatusBadge status="failed" />
          </div>

          <div className="grid divide-y sm:grid-cols-3 sm:divide-x sm:divide-y-0 divide-border-main border-b border-border-main">
            <div className="p-5">
              <p className="text-[13px] text-fg-secondary">Root Failure</p>
              <p className="mt-1.5 text-[15px] font-semibold text-fg">
                Outdoor Venue
              </p>
              <p className="mt-1 text-[13px] text-red-400">Storm closure (-90m)</p>
            </div>
            <div className="p-5">
              <p className="text-[13px] text-fg-secondary">Blocked Cascade</p>
              <p className="mt-1.5 text-[15px] font-semibold text-fg">
                Stage & Seating
              </p>
              <p className="mt-1 text-[13px] text-fg-secondary">
                Blocks Live Performance
              </p>
            </div>
            <div className="p-5">
              <p className="text-[13px] text-fg-secondary">Isolated Branch</p>
              <p className="mt-1.5 text-[15px] font-semibold text-fg">
                Merchandise Booth
              </p>
              <p className="mt-1 text-[13px] text-emerald-400">Remains healthy</p>
            </div>
          </div>

          <div className="p-5 space-y-4">
            <ImpactBar
              score={89}
              size="lg"
              label="Pre-Recovery Operational Impact"
            />
            <div className="flex flex-wrap items-center justify-between gap-3">
              <span className="tabular-nums font-mono text-[13px] text-fg-secondary">
                7 nodes impacted · +120 min delay
              </span>
              <Link href={ROUTES.SIMULATE("evt_001")}>
                <Button size="sm" variant="secondary">
                  Open Command Center
                  <ArrowRight className="h-3.5 w-3.5" />
                </Button>
              </Link>
            </div>
          </div>
        </div>

        {/* Right: Agentic Recovery Validation */}
        <div className="lg:col-span-5 flex flex-col justify-between">
          <div className="border-b border-border-main bg-surface px-5 py-4 md:px-6">
            <h2 className="text-base font-semibold text-fg">
              Constraint-Checked AI Recovery
            </h2>
            <p className="mt-0.5 text-[13px] text-fg-secondary">
              Evaluates backup capacity and emergency budget limits
            </p>
          </div>

          <div className="divide-y divide-border-main flex-1">
            <div className="p-5 space-y-1.5">
              <div className="flex items-center justify-between gap-3 text-sm font-medium text-red-300">
                <span className="inline-flex items-center gap-2">
                  <XCircle className="h-3.5 w-3.5 shrink-0" />
                  Move everyone indoors
                </span>
                <span>Rejected</span>
              </div>
              <p className="text-[13px] leading-relaxed text-fg-secondary">
                Indoor Hall B cap (3,000) leaves 2,000 attendees unaccommodated.
              </p>
            </div>

            <div className="p-5 space-y-1.5">
              <div className="flex items-center justify-between gap-3 text-sm font-medium text-emerald-300">
                <span className="inline-flex items-center gap-2">
                  <CheckCircle2 className="h-3.5 w-3.5 shrink-0" />
                  Split into two indoor sessions
                </span>
                <span className="tabular-nums font-mono whitespace-nowrap">
                  ₹80,000 · Validated
                </span>
              </div>
              <p className="text-[13px] leading-relaxed text-fg-secondary">
                2,500 attendees/session fits Hall B; impact drops 89 → 30.
              </p>
            </div>
          </div>

          <div className="border-t border-border-main p-5">
            <Link href={ROUTES.RECOVERY("sim_001")} className="block">
              <Button variant="ai" className="w-full">
                Inspect AI Recovery Plan
                <ArrowRight className="h-4 w-4" />
              </Button>
            </Link>
          </div>
        </div>
      </div>
    </section>
  );
}
