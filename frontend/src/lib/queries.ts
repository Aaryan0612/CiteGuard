import {
  QueryClient,
  useInfiniteQuery,
  useMutation,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query";
import { api, ApiError, isBackendUnavailable } from "@/lib/api";
import type {
  ParseRequest,
  PromptComparisonRequest,
  ReviewRequest,
  VerificationRequest,
} from "@/types/api";

export function createQueryClient(): QueryClient {
  return new QueryClient({
    defaultOptions: {
      queries: {
        staleTime: 15_000,
        refetchOnWindowFocus: false,
        retry: (failureCount, error) => {
          if (error instanceof ApiError && error.status < 500) return false;
          return failureCount < 1;
        },
      },
      mutations: {
        retry: false,
      },
    },
  });
}

export const queryKeys = {
  health: ["health"] as const,
  samples: ["samples"] as const,
  runs: (limit: number, offset: number) => ["runs", { limit, offset }] as const,
  runsInfinite: ["runs", "infinite"] as const,
  run: (runId: string) => ["run", runId] as const,
};

export function useHealth() {
  return useQuery({
    queryKey: queryKeys.health,
    queryFn: ({ signal }) => api.getHealth(signal),
    refetchInterval: 30_000,
    refetchOnWindowFocus: true,
    staleTime: 10_000,
  });
}

export type BackendState = "online" | "degraded" | "offline" | "checking";

export function backendStateFromHealth(
  health: ReturnType<typeof useHealth>,
): BackendState {
  if (health.isPending) return "checking";
  if (health.isError) return "offline";
  return health.data?.status === "degraded" ? "degraded" : "online";
}

export function useSamples(enabled = true) {
  return useQuery({
    queryKey: queryKeys.samples,
    queryFn: ({ signal }) => api.getSamples(signal),
    enabled,
    staleTime: 5 * 60_000,
    retry: (failureCount, error) => {
      if (isBackendUnavailable(error)) return failureCount < 1;
      return false;
    },
  });
}

export function useRuns(limit = 8, offset = 0) {
  return useQuery({
    queryKey: queryKeys.runs(limit, offset),
    queryFn: ({ signal }) => api.listRuns({ limit, offset }, signal),
  });
}

export function useInfiniteRuns(limit = 50) {
  return useInfiniteQuery({
    queryKey: queryKeys.runsInfinite,
    queryFn: ({ pageParam, signal }) => api.listRuns({ limit, offset: pageParam }, signal),
    initialPageParam: 0,
    getNextPageParam: (lastPage, allPages) => {
      const loaded = allPages.reduce((total, page) => total + page.runs.length, 0);
      if (loaded >= lastPage.dashboard.total_runs) return undefined;
      if (lastPage.runs.length === 0) return undefined;
      return loaded;
    },
  });
}

export function useRun(runId: string | undefined) {
  return useQuery({
    queryKey: queryKeys.run(runId ?? "missing"),
    queryFn: ({ signal }) => api.getRun(runId as string, signal),
    enabled: Boolean(runId),
  });
}

export function useParseReferences() {
  return useMutation({
    mutationFn: (payload: ParseRequest) => api.parseReferences(payload),
  });
}

export function useVerifyReferences() {
  return useMutation({
    mutationFn: (payload: VerificationRequest) => api.verifyReferences(payload),
  });
}

export function useReviewReference(runId: string, refId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: ReviewRequest) => api.reviewReference(runId, refId, payload),
    onSuccess: async () => {
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: queryKeys.run(runId) }),
        queryClient.invalidateQueries({ queryKey: ["runs"] }),
      ]);
    },
  });
}

export function useDeleteRun() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (runId: string) => api.deleteRun(runId),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["runs"] });
    },
  });
}

export function useExportRun(runId: string) {
  return useMutation({
    mutationFn: (format: "json" | "csv" | "pdf") => api.exportRun(runId, format),
  });
}

export function useComparePrompts() {
  return useMutation({
    mutationFn: (payload: PromptComparisonRequest) => api.comparePrompts(payload),
  });
}
