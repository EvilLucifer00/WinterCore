import { describe, expect, it } from "vitest";
import { eventDetailsSchema } from "@/schemas/eventSchema";

describe("eventDetailsSchema", () => {
  const validPayload = {
    name: "Winter Solstice Concert",
    occasion: "concert",
    location: "New Delhi",
    start_datetime: "2026-12-21T18:00",
    duration_minutes: 240,
    expected_attendees: 5000,
    venue_type: "outdoor",
    budget_inr: 1000000,
    emergency_budget_inr: 100000,
    available_volunteers: 45,
    description: "",
  };

  it("accepts a valid event details payload", () => {
    const res = eventDetailsSchema.safeParse(validPayload);
    expect(res.success).toBe(true);
  });

  it("rejects negative capacity / attendees", () => {
    const res = eventDetailsSchema.safeParse({
      ...validPayload,
      expected_attendees: -10,
    });
    expect(res.success).toBe(false);
  });

  it("rejects emergency budget exceeding total budget", () => {
    const res = eventDetailsSchema.safeParse({
      ...validPayload,
      budget_inr: 50000,
      emergency_budget_inr: 100000,
    });
    expect(res.success).toBe(false);
  });
});
