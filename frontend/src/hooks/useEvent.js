import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { eventApi } from "@/api/eventApi";
import { QUERY_KEYS } from "@/constants/queryKeys";

export function useEvents() {
  return useQuery({
    queryKey: QUERY_KEYS.events,
    queryFn: eventApi.list,
  });
}

export function useEvent(eventId) {
  return useQuery({
    queryKey: QUERY_KEYS.event(eventId),
    queryFn: () => eventApi.get(eventId),
    enabled: Boolean(eventId),
  });
}

export function useCreateEvent() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: eventApi.create,
    onSuccess: (created) => {
      queryClient.invalidateQueries({ queryKey: QUERY_KEYS.events });
      if (created?.id) {
        queryClient.setQueryData(QUERY_KEYS.event(created.id), created);
      }
    },
  });
}
