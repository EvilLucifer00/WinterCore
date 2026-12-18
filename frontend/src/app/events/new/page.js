import { DashboardLayout } from "@/layouts/DashboardLayout";
import { PageHeader } from "@/components/common/PageHeader";
import { EventWizard } from "@/features/event/EventWizard";

export default function CreateEventPage() {
  return (
    <DashboardLayout>
      <PageHeader
        title="Create Resilient Event"
        description="Configure your celebration details, dynamic checklist, and backup resources in 5 guided steps."
      />
      <EventWizard />
    </DashboardLayout>
  );
}
