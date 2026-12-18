import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { graphApi } from "@/api/graphApi";
import { QUERY_KEYS } from "@/constants/queryKeys";

export function useGraph(eventId) {
  return useQuery({
    queryKey: QUERY_KEYS.graph(eventId),
    queryFn: () => graphApi.get(eventId),
    enabled: Boolean(eventId),
  });
}

export function useGenerateGraph() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (eventId) => graphApi.generate(eventId),
    onSuccess: (graph, eventId) => {
      queryClient.setQueryData(QUERY_KEYS.graph(eventId), graph);
    },
  });
}

export function useUpdateGraph(eventId) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload) => graphApi.update(eventId, payload),
    onSuccess: (updated) => {
      queryClient.setQueryData(QUERY_KEYS.graph(eventId), updated);
    },
  });
}

export function useValidateGraph(eventId) {
  return useMutation({
    mutationFn: (payload) => graphApi.validate(eventId, payload),
  });
}
