import { z } from "zod";

export const scenarioConfigSchema = z.object({
  type: z.string().min(1, "Select a failure scenario."),
  target_node: z.string().min(1, "Select a target node."),
  severity: z.coerce.number().min(10).max(100).default(90),
  cause: z.string().optional().default(""),
});
