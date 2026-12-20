"use client";

import { Suspense } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { Menu, Play, Plus } from "lucide-react";
import { Logo } from "./Logo";
import { Button } from "@/components/ui/button";
import { ROUTES } from "@/constants/routes";
import { useUiStore } from "@/store/uiStore";
import { cn } from "@/lib/utils";

const NAV_ITEMS = [
  {
    label: "Events",
    href: ROUTES.EVENTS,
    isActive: (p) =>
      p.startsWith("/events") && p !== ROUTES.CREATE_EVENT && !p.includes("/simulate"),
  },
  {
    label: "Command Center",
    href: ROUTES.SIMULATE("evt_001"),
    isActive: (p) => p.includes("/simulate"),
  },
  {
    label: "History",
    href: ROUTES.HISTORY,
    isActive: (p) => p === ROUTES.HISTORY,
  },
];

export function Navbar(props) {
  return (
    <Suspense
      fallback={<header className="no-print h-16 border-b border-border-main bg-surface" />}
    >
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
      className={cn(
        "no-print sticky top-0 z-30 h-16 w-full border-b border-border-main bg-surface",
        showSidebarToggle ? "px-4 md:px-6" : "px-6 md:px-10 lg:px-14"
      )}
    >
      <div className="flex h-full items-center justify-between gap-4">
        {/* Left: brand lockup */}
        <div className="flex items-center gap-3 md:flex-1">
          {showSidebarToggle ? (
            <button
              type="button"
              onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
              aria-label="Toggle navigation menu"
              className="rounded-lg border border-border-main bg-card p-2 text-fg-secondary transition-[color,background-color,border-color] duration-150 ease-out hover:border-accent hover:bg-elevated hover:text-fg lg:hidden cursor-pointer"
            >
              <Menu className="h-4 w-4" />
            </button>
          ) : null}
          <Logo />
        </div>

        {/* Center: crisp typographic links with bottom hairline active indicator */}
        <nav
          aria-label="Top navigation"
          className="hidden h-full items-center gap-8 md:flex"
        >
          {NAV_ITEMS.map(({ label, href, isActive }) => {
            const active = isActive(pathname);
            return (
              <Link
                key={href}
                href={href}
                className={cn(
                  "relative inline-flex h-full items-center text-[13px] font-medium tracking-[0.01em] transition-colors duration-150 ease-out focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-accent",
                  active
                    ? "text-fg"
                    : "text-fg-secondary hover:text-fg"
                )}
              >
                {label}
                <span
                  aria-hidden="true"
                  className={cn(
                    "absolute inset-x-0 bottom-0 h-[1.5px] bg-fg transition-[opacity,transform] duration-200 ease-out",
                    active ? "scale-x-100 opacity-100" : "scale-x-50 opacity-0"
                  )}
                />
              </Link>
            );
          })}
        </nav>

        {/* Right: quiet secondary action + single crisp primary CTA */}
        <div className="flex items-center justify-end gap-2 md:flex-1">
          <Button
            variant="ghost"
            size="sm"
            onClick={() => router.push(ROUTES.SIMULATE("evt_001"))}
          >
            <Play className="h-3.5 w-3.5" />
            <span className="hidden sm:inline">Try Demo</span>
            <span className="sm:hidden">Demo</span>
          </Button>
          <span aria-hidden="true" className="hidden h-4 w-px bg-border-main sm:block" />
          <Button
            variant="primary"
            size="sm"
            onClick={() => router.push(ROUTES.CREATE_EVENT)}
          >
            <Plus className="h-3.5 w-3.5" />
            <span>Create Event</span>
          </Button>
        </div>
      </div>
    </header>
  );
}
