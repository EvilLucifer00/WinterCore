import { apiClient, USE_MOCKS } from "./client";
import { ENDPOINTS } from "./endpoints";
import { mockApi } from "@/mocks/mockApi";

export const graphApi = {
  generate: async (eventId) => {
    if (USE_MOCKS) return mockApi.generateGraph(eventId);
    const { data } = await apiClient.post(ENDPOINTS.EVENT_GRAPH(eventId));
    return data;
  },
  get: async (eventId) => {
    if (USE_MOCKS) return mockApi.getGraph(eventId);
    const { data } = await apiClient.get(ENDPOINTS.EVENT_GRAPH(eventId));
    return data;
  },
  update: async (eventId, graphPayload) => {
    if (USE_MOCKS) return mockApi.updateGraph(eventId, graphPayload);
    const { data } = await apiClient.put(ENDPOINTS.EVENT_GRAPH(eventId), graphPayload);
    return data;
  },
  validate: async (eventId, graphPayload) => {
    if (USE_MOCKS) return mockApi.validateGraph(eventId, graphPayload);
    const { data } = await apiClient.post(
      ENDPOINTS.EVENT_GRAPH_VALIDATE(eventId),
      graphPayload ?? undefined
    );
    return data;
  },
};
