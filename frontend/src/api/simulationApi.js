import { apiClient, USE_MOCKS } from "./client";
import { ENDPOINTS } from "./endpoints";
import { mockApi } from "@/mocks/mockApi";

export const simulationApi = {
  getScenarios: async (eventId) => {
    if (USE_MOCKS) return mockApi.getScenarios(eventId);
    const { data } = await apiClient.get(ENDPOINTS.EVENT_SCENARIOS(eventId));
    return data;
  },
  run: async (payload) => {
    if (USE_MOCKS) return mockApi.runSimulation(payload);
    const { data } = await apiClient.post(ENDPOINTS.SIMULATIONS, payload);
    return data;
  },
  runBatch: async (eventId) => {
    if (USE_MOCKS) return mockApi.runBatchSimulation(eventId);
    const { data } = await apiClient.post(ENDPOINTS.SIMULATIONS_BATCH, { event_id: eventId });
    return data;
  },
  get: async (simulationId) => {
    if (USE_MOCKS) return mockApi.getSimulation(simulationId);
    const { data } = await apiClient.get(ENDPOINTS.SIMULATION(simulationId));
    return data;
  },
  getLogs: async (simulationId) => {
    if (USE_MOCKS) return mockApi.getSimulationLogs(simulationId);
    const { data } = await apiClient.get(ENDPOINTS.SIMULATION_LOGS(simulationId));
    return data;
  },
  listHistory: async () => {
    if (USE_MOCKS) return mockApi.listHistory();
    const { data } = await apiClient.get(ENDPOINTS.SIMULATIONS);
    return data;
  },
};
