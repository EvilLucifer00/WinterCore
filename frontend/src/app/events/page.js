"use client";

import Link from "next/link";
import { Activity, Calendar, GitBranch, MapPin, Plus, Users } from "lucide-react";
import { DashboardLayout } from "@/layouts/DashboardLayout";
import { PageHeader } from "@/components/common/PageHeader";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { LoadingSpinner, ErrorState } from "@/components/common/States";
import { useEvents } from "@/hooks/useEvent";
import { ROUTES } from "@/constants/routes";
import { formatCurrency } from "@/utils/formatCurrency";
import { formatDate } from "@/utils/formatDate";

export default function EventsPage() {
  const { data: events, isLoading, isError, refetch } = useEvents();

  return (
    <DashboardLayout>
      <PageHeader
        title="Configured Events"
        description="Manage winter celebration blueprints, inspect dependency graphs, or launch simulations."
        actions={
          <Link href={ROUTES.CREATE_EVENT}>
            <Button>
              <Plus className="h-4 w-4" />
              Create Event
            </Button>
          </Link>
        }
      />

      {isLoading ? <LoadingSpinner label="Loading events..." /> : null}
      {isError ? <ErrorState onRetry={refetch} /> : null}

      {events ? (
        <div className="grid gap-4 md:grid-cols-2">
          {events.map((evt) => (
            <Card key={evt.id} className="flex flex-col justify-between">
              <CardHeader className="border-b border-border-main">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <Badge tone={evt.status === "graph_confirmed" ? "healthy" : "warning"}>
                      {evt.occasion?.toUpperCase()} · {evt.status?.replace("_", " ")}
                    </Badge>
                    <CardTitle className="mt-2 text-lg">{evt.name}</CardTitle>
                  </div>
                  <span className="font-mono text-xs text-fg-secondary">{evt.id}</span>
                </div>
              </CardHeader>
              <CardContent className="space-y-4 pt-4">
                <p className="text-sm text-fg-secondary">{evt.description || "No description provided."}</p>
                <div className="grid grid-cols-2 gap-3 text-xs text-fg-secondary">
                  <div className="flex items-center gap-1.5">
                    <MapPin className="h-3.5 w-3.5 text-fg-secondary" />
                    <span className="truncate">{evt.location}</span>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <Calendar className="h-3.5 w-3.5 text-fg-secondary" />
                    <span>{formatDate(evt.start_datetime)}</span>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <Users className="h-3.5 w-3.5 text-fg-secondary" />
                    <span>{Number(evt.expected_attendees).toLocaleString("en-IN")} attendees</span>
                  </div>
                  <div>
                    Reserve:{" "}
                    <span className="font-semibold text-fg">
                      {formatCurrency(evt.emergency_budget_inr)}
                    </span>
                  </div>
                </div>

                <div className="flex flex-wrap gap-2 pt-2">
                  <Link href={ROUTES.GRAPH_REVIEW(evt.id)}>
                    <Button variant="secondary" size="sm">
                      <GitBranch className="h-3.5 w-3.5" />
                      Dependency Graph
                    </Button>
                  </Link>
                  <Link href={ROUTES.SIMULATE(evt.id)}>
                    <Button size="sm">
                      <Activity className="h-3.5 w-3.5" />
                      Simulation Center
                    </Button>
                  </Link>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      ) : null}
    </DashboardLayout>
  );
}
