import { apiClient, USE_MOCKS } from "./client";
import { ENDPOINTS } from "./endpoints";

export const healthApi = {
  check: async () => {
    if (USE_MOCKS) {
      return {
        status: "ok",
        service: "WinterCore Mock API",
        version: "mock",
        storage_backend: "memory",
        environment: "mock",
      };
    }
    const { data } = await apiClient.get(ENDPOINTS.HEALTH);
    return data;
  },
  ready: async () => {
    if (USE_MOCKS) {
      return {
        ready: true,
        checks: { mock_store: "ok" },
      };
    }
    const { data } = await apiClient.get(ENDPOINTS.READY);
    return data;
  },
};
