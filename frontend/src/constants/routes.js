export const ROUTES = {
  HOME: "/",
  EVENTS: "/events",
  CREATE_EVENT: "/events/new",
  GRAPH_REVIEW: (eventId) => `/events/${eventId}/graph`,
  SIMULATE: (eventId) => `/events/${eventId}/simulate`,
  VULNERABILITIES: (eventId) => `/events/${eventId}/vulnerabilities`,
  RECOVERY: (simulationId) => `/simulations/${simulationId}/recovery`,
  REPORT: (simulationId) => `/simulations/${simulationId}/report`,
  HISTORY: "/history",
};
