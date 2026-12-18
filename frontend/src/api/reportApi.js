import { apiClient, USE_MOCKS } from "./client";
import { ENDPOINTS } from "./endpoints";
import { mockApi } from "@/mocks/mockApi";

export const reportApi = {
  get: async (simulationId) => {
    if (USE_MOCKS) return mockApi.getReport(simulationId);
    const { data } = await apiClient.get(ENDPOINTS.SIMULATION_REPORT(simulationId));
    return data;
  },
};
