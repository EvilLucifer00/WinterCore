import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { simulationApi } from "@/api/simulationApi";
import { recoveryApi } from "@/api/recoveryApi";
import { reportApi } from "@/api/reportApi";
import { QUERY_KEYS } from "@/constants/queryKeys";

export function useBatchSimulation(eventId) {
  return useQuery({
    queryKey: QUERY_KEYS.batchSimulation(eventId),
    queryFn: () => simulationApi.runBatch(eventId),
    enabled: Boolean(eventId),
  });
}

export function useRunBatchSimulation(eventId) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => simulationApi.runBatch(eventId),
    onSuccess: (data) => {
      queryClient.setQueryData(QUERY_KEYS.batchSimulation(eventId), data);
    },
  });
}

export function useRecovery(simulationId) {
  return useQuery({
    queryKey: QUERY_KEYS.recovery(simulationId),
    queryFn: () => recoveryApi.generate(simulationId),
    enabled: Boolean(simulationId),
  });
}

export function useGenerateRecovery() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (simulationId) => recoveryApi.generate(simulationId),
    onSuccess: (data, simulationId) => {
      queryClient.setQueryData(QUERY_KEYS.recovery(simulationId), data);
    },
  });
}

export function useReport(simulationId) {
  return useQuery({
    queryKey: QUERY_KEYS.report(simulationId),
    queryFn: () => reportApi.get(simulationId),
    enabled: Boolean(simulationId),
  });
}
