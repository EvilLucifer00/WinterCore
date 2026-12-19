export const ENDPOINTS = {
  // Health
  HEALTH: "/health",
  READY: "/ready",

  // Templates
  TEMPLATES: "/templates",
  TEMPLATE_BY_OCCASION: (occasion) => `/templates/${occasion}`,
  TEMPLATE_SCENARIOS: (occasion) => `/templates/${occasion}/scenarios`,

  // Events
  EVENTS: "/events",
  EVENT: (id) => `/events/${id}`,
  EVENT_GRAPH: (id) => `/events/${id}/graph`,
  EVENT_GRAPH_VALIDATE: (id) => `/events/${id}/graph/validate`,
  EVENT_SCENARIOS: (id) => `/events/${id}/scenarios`,
  EVENT_SIMULATIONS: (id) => `/events/${id}/simulations`,

  // Simulations
  SIMULATIONS: "/simulations",
  SIMULATIONS_BATCH: "/simulations/batch",
  SIMULATION: (id) => `/simulations/${id}`,
  SIMULATION_LOGS: (id) => `/simulations/${id}/logs`,

  // Recovery & Optimization
  SIMULATION_RECOVERY: (id) => `/simulations/${id}/recovery`,
  SIMULATION_VALIDATE_PLAN: (id) => `/simulations/${id}/validate-plan`,
  SIMULATION_OPTIMIZE: (id) => `/simulations/${id}/optimize`,
  SIMULATION_REPLAY: (id) => `/simulations/${id}/replay`,
  SIMULATION_COMPARISON: (id) => `/simulations/${id}/comparison`,

  // Reports
  SIMULATION_REPORT: (id) => `/simulations/${id}/report`,
};
