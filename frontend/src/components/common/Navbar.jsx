"use client";

import { Suspense } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { Activity, Menu, Play, Plus } from "lucide-react";
import { Logo } from "./Logo";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { ROUTES } from "@/constants/routes";
import { useUiStore } from "@/store/uiStore";
import { USE_MOCKS } from "@/api/client";

export function Navbar(props) {
  return (
    <Suspense fallback={<header className="no-print h-16 border-b border-border-main bg-surface" />}>
      <NavbarInner {...props} />
    </Suspense>
  );
}

function NavbarInner({ showSidebarToggle = false }) {
  const pathname = usePathname();
  const router = useRouter();
  const setMobileMenuOpen = useUiStore((s) => s.setMobileMenuOpen);
  const mobileMenuOpen = useUiStore((s) => s.mobileMenuOpen);

  return (
    <header
      className={
        showSidebarToggle
          ? "no-print sticky top-0 z-30 flex h-16 items-center justify-between border-b border-border-main bg-surface px-4 md:px-6"
          : "no-print sticky top-0 z-30 flex h-16 items-center justify-between border-b border-border-main bg-surface px-6 md:px-10 lg:px-14"
      }
    >
      <div className="flex items-center gap-3">
        {showSidebarToggle ? (
          <button
            type="button"
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
            aria-label="Toggle navigation menu"
            className="rounded-lg border border-border-main p-2 text-fg-secondary hover:text-fg lg:hidden cursor-pointer"
          >
            <Menu className="h-4 w-4" />
          </button>
        ) : null}
        <Logo />
        <Badge tone={USE_MOCKS ? "ice" : "healthy"} className="hidden sm:inline-flex">
          <Activity className="h-3 w-3" />
          {USE_MOCKS ? "Mock Simulation Engine" : "Live FastAPI Engine"}
        </Badge>
      </div>

      <nav aria-label="Top navigation" className="hidden items-center gap-6 text-sm md:flex">
        <Link
          href={ROUTES.EVENTS}
          className={
            pathname.startsWith("/events") && pathname !== ROUTES.CREATE_EVENT
              ? "font-medium text-fg-secondary"
              : "text-fg-secondary hover:text-fg"
          }
        >
          Events
        </Link>
        <Link
          href={ROUTES.SIMULATE("evt_001")}
          className={
            pathname.includes("/simulate")
              ? "font-medium text-fg-secondary"
              : "text-fg-secondary hover:text-fg"
          }
        >
          Command Center
        </Link>
        <Link
          href={ROUTES.HISTORY}
          className={
            pathname === ROUTES.HISTORY
              ? "font-medium text-fg-secondary"
              : "text-fg-secondary hover:text-fg"
          }
        >
          History
        </Link>
      </nav>

      <div className="flex items-center gap-2.5">
        <Button
          variant="secondary"
          size="sm"
          onClick={() => router.push(ROUTES.SIMULATE("evt_001"))}
        >
          <Play className="h-3.5 w-3.5 text-fg-secondary" />
          <span className="hidden sm:inline">Try Demo Event</span>
          <span className="sm:hidden">Demo</span>
        </Button>
        <Button size="sm" onClick={() => router.push(ROUTES.CREATE_EVENT)}>
          <Plus className="h-3.5 w-3.5" />
          <span>Create Event</span>
        </Button>
      </div>
    </header>
  );
}
