import { apiClient, USE_MOCKS } from "./client";
import { ENDPOINTS } from "./endpoints";
import { mockApi } from "@/mocks/mockApi";

export const templateApi = {
  getAll: async () => {
    if (USE_MOCKS) return mockApi.getTemplates();
    const { data } = await apiClient.get(ENDPOINTS.TEMPLATES);
    return data;
  },
  getByOccasion: async (occasion) => {
    if (USE_MOCKS) return mockApi.getTemplateByOccasion(occasion);
    const { data } = await apiClient.get(ENDPOINTS.TEMPLATE_BY_OCCASION(occasion));
    return data;
  },
  getScenarios: async (occasion) => {
    if (USE_MOCKS) return mockApi.getTemplateScenarios(occasion);
    const { data } = await apiClient.get(ENDPOINTS.TEMPLATE_SCENARIOS(occasion));
    return data;
  },
};
