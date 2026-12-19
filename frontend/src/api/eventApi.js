import { apiClient, USE_MOCKS } from "./client";
import { ENDPOINTS } from "./endpoints";
import { mockApi } from "@/mocks/mockApi";

export const eventApi = {
  list: async (params) => {
    if (USE_MOCKS) return mockApi.listEvents();
    const { data } = await apiClient.get(ENDPOINTS.EVENTS, { params });
    return data;
  },
  get: async (eventId) => {
    if (USE_MOCKS) return mockApi.getEvent(eventId);
    const { data } = await apiClient.get(ENDPOINTS.EVENT(eventId));
    return data;
  },
  create: async (payload) => {
    if (USE_MOCKS) return mockApi.createEvent(payload);
    const { data } = await apiClient.post(ENDPOINTS.EVENTS, payload);
    return data;
  },
  update: async (eventId, payload) => {
    if (USE_MOCKS) return mockApi.updateEvent(eventId, payload);
    const { data } = await apiClient.patch(ENDPOINTS.EVENT(eventId), payload);
    return data;
  },
  remove: async (eventId) => {
    if (USE_MOCKS) return mockApi.deleteEvent(eventId);
    await apiClient.delete(ENDPOINTS.EVENT(eventId));
    return { deleted: true, id: eventId };
  },
};
