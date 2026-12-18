import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { simulationApi } from "@/api/simulationApi";
import { QUERY_KEYS } from "@/constants/queryKeys";

export function useScenarios(eventId) {
  return useQuery({
    queryKey: QUERY_KEYS.scenarios(eventId),
    queryFn: () => simulationApi.getScenarios(eventId),
    enabled: Boolean(eventId),
  });
}

export function useSimulation(simulationId) {
  return useQuery({
    queryKey: QUERY_KEYS.simulation(simulationId),
    queryFn: () => simulationApi.get(simulationId),
    enabled: Boolean(simulationId),
  });
}

export function useRunSimulation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: simulationApi.run,
    onSuccess: (sim) => {
      if (sim?.simulation_id) {
        queryClient.setQueryData(QUERY_KEYS.simulation(sim.simulation_id), sim);
      }
      queryClient.invalidateQueries({ queryKey: QUERY_KEYS.simulations });
    },
  });
}

export function useSimulationLogs(simulationId) {
  return useQuery({
    queryKey: QUERY_KEYS.simulationLogs(simulationId),
    queryFn: () => simulationApi.getLogs(simulationId),
    enabled: Boolean(simulationId),
  });
}

export function useSimulationHistory() {
  return useQuery({
    queryKey: QUERY_KEYS.simulations,
    queryFn: simulationApi.listHistory,
  });
}
