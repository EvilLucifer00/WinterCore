"use client";

import Link from "next/link";
import { ArrowRight, Play } from "lucide-react";
import { Button } from "@/components/ui/button";
import { SnowflakeCanvas } from "@/features/landing/SnowflakeCanvas";
import { ROUTES } from "@/constants/routes";

export function HeroSection() {
  return (
    <section className="border-b border-border-main py-10 md:py-14 lg:py-16">
      <div className="w-full px-6 md:px-10 lg:px-14">
        <div className="grid items-center gap-10 lg:grid-cols-12 lg:gap-6">
          <div className="space-y-6 lg:col-span-7">
            <h1 className="font-display text-4xl font-bold tracking-[-0.03em] text-fg sm:text-5xl lg:text-[3.5rem] lg:leading-[1.08]">
              WinterCore
              <span className="mt-2 block text-accent">
                Rehearse the worst. Deliver the celebration.
              </span>
            </h1>

            <p className="max-w-2xl text-base leading-relaxed text-fg-secondary sm:text-lg">
              Simulate event failures, trace cascading dependencies across venues and
              vendors, and validate constraint-checked AI contingency plans before gates open.
            </p>

            <div className="flex flex-wrap items-center gap-3 pt-1">
              <Link href={ROUTES.CREATE_EVENT}>
                <Button size="lg">
                  Create Event
                  <ArrowRight className="h-4 w-4" />
                </Button>
              </Link>
              <Link href={ROUTES.SIMULATE("evt_001")}>
                <Button variant="secondary" size="lg">
                  <Play className="h-4 w-4 text-fg-secondary" />
                  Try Demo Event
                </Button>
              </Link>
            </div>
          </div>

          <div className="lg:col-span-5">
            <SnowflakeCanvas />
          </div>
        </div>
      </div>
    </section>
  );
}
