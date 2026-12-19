import { recoveryClient, USE_MOCKS } from "./client";
import { ENDPOINTS } from "./endpoints";
import { mockApi } from "@/mocks/mockApi";

export const recoveryApi = {
  generate: async (simulationId) => {
    if (USE_MOCKS) return mockApi.generateRecovery(simulationId);
    const { data } = await recoveryClient.post(ENDPOINTS.SIMULATION_RECOVERY(simulationId));
    return data;
  },
  validatePlan: async (simulationId, payload) => {
    if (USE_MOCKS) return mockApi.validatePlan(simulationId, payload);
    const { data } = await recoveryClient.post(
      ENDPOINTS.SIMULATION_VALIDATE_PLAN(simulationId),
      payload
    );
    return data;
  },
  optimize: async (simulationId, payload) => {
    if (USE_MOCKS) return mockApi.optimizeRecovery(simulationId, payload);
    const { data } = await recoveryClient.post(
      ENDPOINTS.SIMULATION_OPTIMIZE(simulationId),
      payload || {}
    );
    return data;
  },
  replay: async (simulationId, payload) => {
    if (USE_MOCKS) return mockApi.replayRecovery(simulationId);
    const { data } = await recoveryClient.post(
      ENDPOINTS.SIMULATION_REPLAY(simulationId),
      payload || {}
    );
    return data;
  },
  getComparison: async (simulationId) => {
    if (USE_MOCKS) return mockApi.getComparison(simulationId);
    const { data } = await recoveryClient.get(ENDPOINTS.SIMULATION_COMPARISON(simulationId));
    return data;
  },
};
