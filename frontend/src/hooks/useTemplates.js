import { useQuery } from "@tanstack/react-query";
import { templateApi } from "@/api/templateApi";
import { QUERY_KEYS } from "@/constants/queryKeys";

export function useTemplates() {
  return useQuery({
    queryKey: QUERY_KEYS.templates,
    queryFn: templateApi.getAll,
  });
}

export function useTemplateByOccasion(occasion) {
  return useQuery({
    queryKey: QUERY_KEYS.templateByOccasion(occasion),
    queryFn: () => templateApi.getByOccasion(occasion),
    enabled: Boolean(occasion),
  });
}
