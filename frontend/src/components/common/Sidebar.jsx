"use client";

import { Suspense } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Activity,
  AlertTriangle,
  CalendarPlus,
  ChevronLeft,
  ChevronRight,
  FileText,
  FolderKanban,
  GitBranch,
  History,
  Sparkles,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { ROUTES } from "@/constants/routes";
import { useUiStore } from "@/store/uiStore";
import { useEventStore } from "@/store/eventStore";
import { useSimulationStore } from "@/store/simulationStore";

export function Sidebar() {
  return (
    <Suspense fallback={<aside className="no-print fixed left-0 top-16 bottom-0 z-20 hidden h-[calc(100dvh-4rem)] w-60 border-r border-border-main bg-surface lg:block" />}>
      <SidebarInner />
    </Suspense>
  );
}

function SidebarInner() {
  const pathname = usePathname();
  const collapsed = useUiStore((s) => s.sidebarCollapsed);
  const toggleSidebar = useUiStore((s) => s.toggleSidebar);
  const mobileMenuOpen = useUiStore((s) => s.mobileMenuOpen);
  const setMobileMenuOpen = useUiStore((s) => s.setMobileMenuOpen);

  const lastEventId = useEventStore((s) => s.lastCreatedEventId) || "evt_001";
  const activeSimId = useSimulationStore((s) => s.activeSimulationId) || "sim_001";

  const eventMatch = pathname.match(/\/events\/([^/]+)/);
  const currentEventId =
    eventMatch && eventMatch[1] !== "new" ? eventMatch[1] : lastEventId;

  const simMatch = pathname.match(/\/simulations\/([^/]+)/);
  const currentSimId = simMatch ? simMatch[1] : activeSimId;

  const navItems = [
    { label: "Events", href: ROUTES.EVENTS, icon: FolderKanban, match: (p) => p === "/events" },
    { label: "Create Event", href: ROUTES.CREATE_EVENT, icon: CalendarPlus, match: (p) => p === "/events/new" },
    {
      label: "Dependency Graph",
      href: ROUTES.GRAPH_REVIEW(currentEventId),
      icon: GitBranch,
      match: (p) => p.includes("/graph"),
    },
    {
      label: "Simulation Center",
      href: ROUTES.SIMULATE(currentEventId),
      icon: Activity,
      match: (p) => p.includes("/simulate"),
    },
    {
      label: "Vulnerabilities",
      href: ROUTES.VULNERABILITIES(currentEventId),
      icon: AlertTriangle,
      match: (p) => p.includes("/vulnerabilities"),
    },
    {
      label: "AI Recovery",
      href: ROUTES.RECOVERY(currentSimId),
      icon: Sparkles,
      match: (p) => p.includes("/recovery"),
    },
    {
      label: "Assessment Report",
      href: ROUTES.REPORT(currentSimId),
      icon: FileText,
      match: (p) => p.includes("/report"),
    },
    {
      label: "Simulation History",
      href: ROUTES.HISTORY,
      icon: History,
      match: (p) => p === "/history",
    },
  ];

  return (
    <>
      {mobileMenuOpen ? (
        <div
          className="fixed inset-0 z-30 bg-black/60 lg:hidden"
          onClick={() => setMobileMenuOpen(false)}
          aria-hidden="true"
        />
      ) : null}

      <aside
        aria-label="Workspace sidebar"
        className={cn(
          "no-print fixed left-0 top-16 bottom-0 z-40 flex h-[calc(100dvh-4rem)] flex-col border-r border-border-main bg-surface transition-all duration-200 lg:z-20",
          collapsed ? "w-[72px]" : "w-60",
          mobileMenuOpen ? "translate-x-0" : "-translate-x-full lg:translate-x-0"
        )}
      >
        <div className="flex items-center justify-between px-3 py-3 border-b border-border-main">
          {!collapsed ? (
            <span className="text-xs font-medium text-fg-secondary">
              Workspace
            </span>
          ) : (
            <span className="mx-auto text-xs font-semibold text-fg-secondary">WC</span>
          )}
          <button
            type="button"
            onClick={toggleSidebar}
            aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
            className="hidden rounded-md p-1 text-fg-secondary hover:bg-card hover:text-fg lg:inline-flex cursor-pointer"
          >
            {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
          </button>
        </div>

        <nav className="flex-1 space-y-1 p-2.5 overflow-y-auto">
          {navItems.map((item) => {
            const active = item.match(pathname);
            const Icon = item.icon;
            return (
              <Link
                key={item.href + item.label}
                href={item.href}
                onClick={() => setMobileMenuOpen(false)}
                title={collapsed ? item.label : undefined}
                className={cn(
                  "flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors duration-150",
                  active
                    ? "bg-elevated text-fg border border-border-main"
                    : "border border-transparent text-fg-secondary hover:bg-card hover:text-fg"
                )}
              >
                <Icon className={cn("h-4 w-4 shrink-0", active ? "text-fg" : "text-fg-secondary")} />
                {!collapsed ? <span className="truncate">{item.label}</span> : null}
              </Link>
            );
          })}
        </nav>

        {!collapsed ? (
          <div className="border-t border-border-main p-3">
            <div className="rounded-lg border border-border-main bg-card p-3 text-xs">
              <p className="font-medium text-fg">Active Event</p>
              <p className="mt-0.5 truncate font-mono text-[11px] text-fg-secondary">{currentEventId}</p>
              <p className="mt-1 text-[11px] text-fg-secondary">Sim: {currentSimId}</p>
            </div>
          </div>
        ) : null}
      </aside>
    </>
  );
}
