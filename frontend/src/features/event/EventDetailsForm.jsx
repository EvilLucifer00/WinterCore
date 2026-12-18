"use client";

import { useEffect } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { eventDetailsSchema } from "@/schemas/eventSchema";
import { Input, Select, Textarea } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";

function FieldWrap({ id, label, required, error, children }) {
  const errId = `${id}-error`;
  return (
    <div className="flex flex-col gap-1.5">
      <label htmlFor={id} className="text-xs font-medium text-fg">
        {label} {required ? <span className="text-red-400" aria-hidden="true">*</span> : null}
      </label>
      {children}
      {error ? (
        <p id={errId} role="alert" className="text-xs text-red-400">
          {error}
        </p>
      ) : null}
    </div>
  );
}

export function EventDetailsForm({ defaultValues, onSaveAndNext, onBack }) {
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm({
    resolver: zodResolver(eventDetailsSchema),
    mode: "onBlur",
    defaultValues,
  });

  useEffect(() => {
    reset(defaultValues);
  }, [defaultValues, reset]);

  const onSubmit = (data) => {
    onSaveAndNext(data);
  };

  return (
    <form onSubmit={handleSubmit(onSubmit)} noValidate className="space-y-6">
      <div>
        <h2 className="text-xl font-semibold text-fg">Basic Event Details</h2>
        <p className="mt-1 text-sm text-fg-secondary">
          Define scale, schedule, venue exposure, and budget reserves used during simulation validation.
        </p>
      </div>

      <Card>
        <CardContent className="grid gap-5 p-6 sm:grid-cols-2">
          <FieldWrap id="evt-name" label="Event name" required error={errors.name?.message}>
            <Input
              id="evt-name"
              aria-invalid={Boolean(errors.name)}
              aria-describedby={errors.name ? "evt-name-error" : undefined}
              {...register("name")}
            />
          </FieldWrap>

          <FieldWrap id="evt-occasion" label="Selected occasion" required error={errors.occasion?.message}>
            <Input
              id="evt-occasion"
              readOnly
              className="capitalize opacity-80"
              {...register("occasion")}
            />
          </FieldWrap>

          <FieldWrap id="evt-location" label="Location" required error={errors.location?.message}>
            <Input
              id="evt-location"
              aria-invalid={Boolean(errors.location)}
              aria-describedby={errors.location ? "evt-location-error" : undefined}
              {...register("location")}
            />
          </FieldWrap>

          <FieldWrap
            id="evt-start"
            label="Event start date and time"
            required
            error={errors.start_datetime?.message}
          >
            <Input
              id="evt-start"
              type="datetime-local"
              aria-invalid={Boolean(errors.start_datetime)}
              aria-describedby={errors.start_datetime ? "evt-start-error" : undefined}
              {...register("start_datetime")}
            />
          </FieldWrap>

          <FieldWrap
            id="evt-duration"
            label="Duration (minutes)"
            required
            error={errors.duration_minutes?.message}
          >
            <Input
              id="evt-duration"
              type="number"
              min={1}
              aria-invalid={Boolean(errors.duration_minutes)}
              aria-describedby={errors.duration_minutes ? "evt-duration-error" : undefined}
              {...register("duration_minutes")}
            />
          </FieldWrap>

          <FieldWrap
            id="evt-attendees"
            label="Expected attendees"
            required
            error={errors.expected_attendees?.message}
          >
            <Input
              id="evt-attendees"
              type="number"
              min={1}
              aria-invalid={Boolean(errors.expected_attendees)}
              aria-describedby={errors.expected_attendees ? "evt-attendees-error" : undefined}
              {...register("expected_attendees")}
            />
          </FieldWrap>

          <FieldWrap id="evt-venue-type" label="Venue type" required error={errors.venue_type?.message}>
            <Select
              id="evt-venue-type"
              aria-invalid={Boolean(errors.venue_type)}
              {...register("venue_type")}
            >
              <option value="outdoor">Outdoor</option>
              <option value="indoor">Indoor</option>
              <option value="hybrid">Hybrid (Outdoor + Indoor)</option>
            </Select>
          </FieldWrap>

          <FieldWrap
            id="evt-volunteers"
            label="Available volunteers"
            required
            error={errors.available_volunteers?.message}
          >
            <Input
              id="evt-volunteers"
              type="number"
              min={0}
              step={1}
              aria-invalid={Boolean(errors.available_volunteers)}
              aria-describedby={errors.available_volunteers ? "evt-volunteers-error" : undefined}
              {...register("available_volunteers")}
            />
          </FieldWrap>

          <FieldWrap
            id="evt-budget"
            label="Total budget (INR)"
            required
            error={errors.budget_inr?.message}
          >
            <Input
              id="evt-budget"
              type="number"
              min={0}
              aria-invalid={Boolean(errors.budget_inr)}
              aria-describedby={errors.budget_inr ? "evt-budget-error" : undefined}
              {...register("budget_inr")}
            />
          </FieldWrap>

          <FieldWrap
            id="evt-emergency-budget"
            label="Emergency budget reserve (INR)"
            required
            error={errors.emergency_budget_inr?.message}
          >
            <Input
              id="evt-emergency-budget"
              type="number"
              min={0}
              aria-invalid={Boolean(errors.emergency_budget_inr)}
              aria-describedby={errors.emergency_budget_inr ? "evt-emergency-budget-error" : undefined}
              {...register("emergency_budget_inr")}
            />
          </FieldWrap>

          <div className="sm:col-span-2">
            <FieldWrap
              id="evt-description"
              label="Additional description (optional)"
              error={errors.description?.message}
            >
              <Textarea
                id="evt-description"
                rows={3}
                placeholder="Notes on terrain, VIP access, or weather constraints..."
                {...register("description")}
              />
            </FieldWrap>
          </div>
        </CardContent>
      </Card>

      <div className="flex items-center justify-between">
        <Button type="button" variant="secondary" onClick={onBack}>
          Back
        </Button>
        <Button type="submit">Continue to Arrangements</Button>
      </div>
    </form>
  );
}
