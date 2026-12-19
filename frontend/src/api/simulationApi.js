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
  runBatch: async (eventId, scenarioIds) => {
    if (USE_MOCKS) return mockApi.runBatchSimulation(eventId);
    const body = { event_id: eventId };
    if (Array.isArray(scenarioIds) && scenarioIds.length > 0) {
      body.scenario_ids = scenarioIds;
    }
    const { data } = await apiClient.post(ENDPOINTS.SIMULATIONS_BATCH, body);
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
  listHistory: async (params) => {
    if (USE_MOCKS) return mockApi.listHistory();
    const { data } = await apiClient.get(ENDPOINTS.SIMULATIONS, { params });
    return data;
  },
  listByEvent: async (eventId, params) => {
    if (USE_MOCKS) return mockApi.listEventHistory(eventId);
    const { data } = await apiClient.get(ENDPOINTS.EVENT_SIMULATIONS(eventId), { params });
    return data;
  },
};
