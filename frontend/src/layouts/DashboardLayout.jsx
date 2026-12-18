"use client";

import { Navbar } from "@/components/common/Navbar";
import { Sidebar } from "@/components/common/Sidebar";
import { useUiStore } from "@/store/uiStore";
import { cn } from "@/lib/utils";

export function DashboardLayout({ children }) {
  const collapsed = useUiStore((s) => s.sidebarCollapsed);

  return (
    <div className="flex min-h-screen flex-col">
      <Navbar showSidebarToggle />
      <div className="flex flex-1">
        <Sidebar />
        <main
          className={cn(
            "flex-1 overflow-x-hidden transition-[padding] duration-200 print:pl-0",
            collapsed ? "lg:pl-[72px]" : "lg:pl-60"
          )}
        >
          <div className="w-full space-y-6 px-6 py-6 md:px-10 lg:px-12 print:px-0 print:py-0">
            {children}
          </div>
        </main>
      </div>
    </div>
  );
}
