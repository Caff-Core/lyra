import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"

import { cancelRender, createRender, getRender, type RenderRequest, type RenderStatus } from "@/lib/api"
import { useEditorStore } from "@/stores/editorStore"

export const POLL_INTERVAL_MS = 1000
const ACTIVE: RenderStatus[] = ["queued", "processing"]

export function isActive(status: RenderStatus | undefined): boolean {
  return status !== undefined && ACTIVE.includes(status)
}

/** Polls the current export job every second while it is queued or processing. */
export function useRenderJob() {
  const jobId = useEditorStore((s) => s.renderJobId)
  return useQuery({
    queryKey: ["render", jobId],
    queryFn: () => getRender(jobId!),
    enabled: jobId !== null,
    refetchInterval: (query) => (isActive(query.state.data?.status) ? POLL_INTERVAL_MS : false),
    retry: false,
  })
}

export function useStartRender() {
  const queryClient = useQueryClient()
  const setRenderJobId = useEditorStore((s) => s.setRenderJobId)
  return useMutation({
    mutationFn: (body: RenderRequest) => createRender(body),
    onSuccess: (job) => {
      queryClient.setQueryData(["render", job.jobId], job)
      setRenderJobId(job.jobId)
    },
  })
}

export function useCancelRender() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (jobId: string) => cancelRender(jobId),
    onSuccess: (_, jobId) => queryClient.invalidateQueries({ queryKey: ["render", jobId] }),
  })
}
