import { z } from "zod";

export const eventDetailsSchema = z
  .object({
    name: z.string().trim().min(2, "Event name is required (min 2 characters)."),
    occasion: z.string().min(1, "Please select an occasion."),
    location: z.string().trim().min(2, "Location is required."),
    start_datetime: z.string().min(1, "Event start date & time is required."),
    duration_minutes: z.coerce
      .number({ invalid_type_error: "Duration must be a number." })
      .positive("Duration must be greater than 0 minutes."),
    expected_attendees: z.coerce
      .number({ invalid_type_error: "Expected attendees must be a number." })
      .int("Expected attendees must be a whole number.")
      .positive("Expected attendees must be positive."),
    venue_type: z.enum(["outdoor", "indoor", "hybrid"], {
      required_error: "Please select a venue type.",
    }),
    budget_inr: z.coerce
      .number({ invalid_type_error: "Total budget must be a number." })
      .min(0, "Total budget cannot be negative."),
    emergency_budget_inr: z.coerce
      .number({ invalid_type_error: "Emergency budget must be a number." })
      .min(0, "Emergency budget cannot be negative."),
    available_volunteers: z.coerce
      .number({ invalid_type_error: "Volunteers must be a number." })
      .int("Volunteer count must be a whole number.")
      .min(0, "Volunteer count cannot be negative."),
    description: z.string().optional().default(""),
  })
  .refine((data) => data.emergency_budget_inr <= data.budget_inr, {
    message: "Emergency budget cannot exceed total event budget.",
    path: ["emergency_budget_inr"],
  });
