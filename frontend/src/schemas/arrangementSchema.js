import { z } from "zod";

export const backupResourceSchema = z.object({
  backup_available: z.boolean().default(false),
  backup_name: z.string().optional().default(""),
  available_quantity: z.coerce.number().min(0, "Quantity cannot be negative.").default(1),
  backup_capacity: z.coerce.number().min(0, "Capacity cannot be negative.").default(0),
  activation_cost_inr: z.coerce.number().min(0, "Activation cost cannot be negative.").default(0),
  activation_time_minutes: z.coerce.number().min(0, "Activation time cannot be negative.").default(30),
  availability_status: z.enum(["standby", "confirmed", "on_call", "unavailable"]).default("standby"),
  primary_resource_id: z.string().optional().default(""),
});

export const customArrangementSchema = z.object({
  label: z.string().trim().min(2, "Arrangement name is required."),
  category: z.string().min(1, "Category is required."),
  priority: z.enum(["low", "medium", "high", "critical"]).default("medium"),
  behaviour: z.enum(["venue", "infrastructure", "vendor", "power", "inventory", "workforce", "transport"]),
  capacity: z.coerce.number().min(0, "Capacity cannot be negative.").default(500),
  booking_cost_inr: z.coerce.number().min(0, "Booking cost cannot be negative.").default(15000),
});
