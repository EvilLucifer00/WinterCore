"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { toast } from "sonner";
import { useTemplates, useTemplateByOccasion } from "@/hooks/useTemplates";
import { useCreateEvent } from "@/hooks/useEvent";
import { useGenerateGraph } from "@/hooks/useGraph";
import { useEventStore } from "@/store/eventStore";
import { ROUTES } from "@/constants/routes";
import { LoadingSpinner, ErrorState } from "@/components/common/States";
import { WizardStepper } from "./WizardStepper";
import { OccasionSelector } from "./OccasionSelector";
import { EventDetailsForm } from "./EventDetailsForm";
import { ArrangementChecklist } from "./ArrangementChecklist";
import { ArrangementConfigForm } from "./ArrangementConfigForm";
import { EventSummary } from "./EventSummary";
import { extractErrorMessage } from "@/utils/errorHandler";

export function EventWizard() {
  const router = useRouter();
  const {
    wizardStep,
    selectedOccasion,
    eventDetails,
    arrangementsConfig,
    customArrangements,
    activeArrangementId,
    setWizardStep,
    setSelectedOccasion,
    setEventDetails,
    initializeFromTemplate,
    toggleArrangement,
    updateArrangementQuantity,
    updateArrangementConfig,
    addCustomArrangement,
    setActiveArrangementId,
    setLastCreatedEventId,
  } = useEventStore();

  const templatesQuery = useTemplates();
  const occasionQuery = useTemplateByOccasion(selectedOccasion);
  const createEventMutation = useCreateEvent();
  const generateGraphMutation = useGenerateGraph();

  useEffect(() => {
    if (occasionQuery.data) {
      initializeFromTemplate(occasionQuery.data);
    }
  }, [occasionQuery.data, initializeFromTemplate]);

  const handleSelectOccasion = (tpl) => {
    setSelectedOccasion(tpl.id, {
      expected_attendees: tpl.default_attendees,
      budget_inr: tpl.default_budget_inr,
      emergency_budget_inr: tpl.default_emergency_budget_inr,
      duration_minutes: tpl.default_duration_minutes,
      venue_type: tpl.default_venue_type,
    });
    toast.success(`Loaded ${tpl.name} template`);
  };

  const handleGenerateGraph = async () => {
    try {
      const selectedArrangements = Object.values(arrangementsConfig)
        .filter((a) => a.selected)
        .map((a) => ({
          id: a.id,
          name: a.label,
          category: a.category,
          type: a.category,
          priority: a.priority,
          available: true,
          depends_on: a.depends_on || [],
          attributes: a.attributes || {},
        }));

      const resources = Object.values(arrangementsConfig)
        .filter((a) => a.selected && a.backup?.backup_available)
        .map((a, idx) => ({
          id: `res_${idx + 1}`,
          name: a.backup.backup_name || `${a.label} Backup`,
          type: "backup",
          primary_resource_id: a.backup.primary_resource_id || a.id,
          available_quantity: Math.max(0, Number(a.backup.available_quantity ?? 1) || 0),
          backup_capacity: Math.max(0, Number(a.backup.backup_capacity ?? 0) || 0),
          activation_cost_inr: Math.max(0, Number(a.backup.activation_cost_inr ?? 0) || 0),
          activation_time_minutes: Math.max(
            0,
            Number(a.backup.activation_time_minutes ?? 30) || 0
          ),
          available: a.backup.availability_status !== "unavailable",
          availability_status: a.backup.availability_status || "standby",
        }));

      // Explicitly match backend EventCreate schema (extra="forbid")
      const payload = {
        name: eventDetails.name,
        occasion: eventDetails.occasion || selectedOccasion,
        location: eventDetails.location || "Unspecified Location",
        start_datetime: eventDetails.start_datetime || null,
        duration_minutes: Math.max(1, Number(eventDetails.duration_minutes) || 240),
        expected_attendees: Math.max(1, Math.round(Number(eventDetails.expected_attendees) || 100)),
        venue_type: eventDetails.venue_type || "outdoor",
        budget_inr: Math.max(0, Number(eventDetails.budget_inr) || 0),
        emergency_budget_inr: Math.max(0, Number(eventDetails.emergency_budget_inr) || 0),
        available_volunteers: Math.max(0, Math.round(Number(eventDetails.available_volunteers) || 0)),
        time_until_event_minutes: 180,
        description: eventDetails.description || "",
        arrangements: selectedArrangements,
        resources,
        dependencies: [],
      };

      const created = await createEventMutation.mutateAsync(payload);
      await generateGraphMutation.mutateAsync(created.id);
      setLastCreatedEventId(created.id);
      toast.success("Event created and dependency graph generated");
      router.push(ROUTES.GRAPH_REVIEW(created.id));
    } catch (err) {
      toast.error(extractErrorMessage(err, "Failed to generate dependency graph"));
    }
  };

  if (templatesQuery.isLoading) {
    return <LoadingSpinner label="Loading occasion templates..." />;
  }

  if (templatesQuery.isError) {
    return <ErrorState onRetry={templatesQuery.refetch} />;
  }

  const hasSelections = Object.keys(arrangementsConfig).length > 0;
  const isSubmitting = createEventMutation.isPending || generateGraphMutation.isPending;

  return (
    <div className="space-y-8">
      <WizardStepper currentStep={wizardStep} onStepClick={setWizardStep} />

      {wizardStep === 1 ? (
        <OccasionSelector
          templates={templatesQuery.data || []}
          selectedOccasion={selectedOccasion}
          hasExistingSelections={hasSelections}
          onSelectOccasion={handleSelectOccasion}
          onNext={() => setWizardStep(2)}
        />
      ) : null}

      {wizardStep === 2 ? (
        <EventDetailsForm
          defaultValues={eventDetails}
          onBack={() => setWizardStep(1)}
          onSaveAndNext={(vals) => {
            setEventDetails(vals);
            setWizardStep(3);
          }}
        />
      ) : null}

      {wizardStep === 3 ? (
        occasionQuery.isLoading ? (
          <LoadingSpinner label="Loading dynamic checklist..." />
        ) : (
          <ArrangementChecklist
            template={occasionQuery.data}
            arrangementsConfig={arrangementsConfig}
            customArrangements={customArrangements}
            onToggle={toggleArrangement}
            onQuantityChange={updateArrangementQuantity}
            onConfigure={(id) => {
              setActiveArrangementId(id);
              setWizardStep(4);
            }}
            onAddCustom={(custom) => {
              addCustomArrangement(custom);
              toast.success(`Added custom arrangement "${custom.label}"`);
            }}
            onBack={() => setWizardStep(2)}
            onNext={() => setWizardStep(4)}
          />
        )
      ) : null}

      {wizardStep === 4 ? (
        <ArrangementConfigForm
          template={occasionQuery.data}
          eventDetails={eventDetails}
          arrangementsConfig={arrangementsConfig}
          customArrangements={customArrangements}
          activeArrangementId={activeArrangementId}
          onSelectActive={setActiveArrangementId}
          onUpdateArrangement={updateArrangementConfig}
          onBack={() => setWizardStep(3)}
          onNext={() => setWizardStep(5)}
        />
      ) : null}

      {wizardStep === 5 ? (
        <EventSummary
          eventDetails={eventDetails}
          arrangementsConfig={arrangementsConfig}
          isSubmitting={isSubmitting}
          onBack={() => setWizardStep(4)}
          onGenerateGraph={handleGenerateGraph}
        />
      ) : null}
    </div>
  );
}
