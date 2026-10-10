import { useState } from "react"
import { AlertCircleIcon, CheckCircle2Icon, DownloadIcon, FilmIcon, Loader2Icon } from "lucide-react"

import { Button } from "@/components/ui/button"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog"
import { Progress } from "@/components/ui/progress"
import { isActive, useCancelRender, useRenderJob, useStartRender } from "@/hooks/useRender"
import { apiUrl, type RenderJob, type RenderRequest } from "@/lib/api"
import { getPreset, type PresetId } from "@/lib/presets"
import { buildRenderRequest, EXPORT_BLOCKER_MESSAGES, type ExportBlocker } from "@/lib/project"
import { CLIP_ERROR_MESSAGES, formatTime } from "@/lib/timing"
import { useEditorStore } from "@/stores/editorStore"

function blockerMessage(reason: ExportBlocker): string {
  return reason === "no-audio" || reason === "no-lyrics"
    ? EXPORT_BLOCKER_MESSAGES[reason]
    : CLIP_ERROR_MESSAGES[reason]
}

function useProjectRequest() {
  const audio = useEditorStore((s) => s.audio)
  const lyrics = useEditorStore((s) => s.lyrics)
  const clip = useEditorStore((s) => s.clip)
  const offsetMs = useEditorStore((s) => s.offsetMs)
  const output = useEditorStore((s) => s.output)
  const defaultEffect = useEditorStore((s) => s.defaultEffect)
  const lineOverrides = useEditorStore((s) => s.lineOverrides)
  return buildRenderRequest({
    audioId: audio?.status === "ready" ? audio.asset!.id : null,
    audioDurationMs: audio?.asset?.durationMs ?? null,
    lyricsId: lyrics?.status === "ready" ? lyrics.asset!.id : null,
    clip,
    offsetMs,
    output,
    defaultEffect,
    lineOverrides,
  })
}

/** "Export MP4" button plus the dialog that starts, tracks and downloads a render. */
export function ExportDialog() {
  const [open, setOpen] = useState(false)
  const project = useProjectRequest()
  const { data: job } = useRenderJob()
  const active = isActive(job?.status)

  return (
    <>
      <Button
        onClick={() => setOpen(true)}
        disabled={!project.ok && !active}
        title={project.ok ? undefined : blockerMessage(project.reason)}
      >
        {active ? <Loader2Icon className="animate-spin" /> : <FilmIcon />}
        {active ? `Exporting ${job!.progress}%` : "Export MP4"}
      </Button>
      <Dialog open={open} onOpenChange={setOpen}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>Export video</DialogTitle>
            <DialogDescription>
              Renders an H.264/AAC MP4 of the selected clip on your Lyra server.
            </DialogDescription>
          </DialogHeader>
          <ExportBody project={project} job={job} />
        </DialogContent>
      </Dialog>
    </>
  )
}

interface ExportBodyProps {
  project: ReturnType<typeof useProjectRequest>
  job: RenderJob | undefined
}

function ExportBody({ project, job }: ExportBodyProps) {
  const start = useStartRender()
  const cancel = useCancelRender()
  const setRenderJobId = useEditorStore((s) => s.setRenderJobId)

  if (job && isActive(job.status)) {
    return (
      <div className="flex flex-col gap-3">
        <div aria-live="polite" className="flex items-center justify-between text-xs">
          <span>{job.status === "queued" ? "Waiting for the renderer…" : "Rendering…"}</span>
          <span className="tabular-nums">{job.progress}%</span>
        </div>
        <Progress value={job.progress} aria-label="Export progress" />
        <DialogFooter>
          <Button variant="outline" onClick={() => cancel.mutate(job.jobId)} disabled={cancel.isPending}>
            Cancel export
          </Button>
        </DialogFooter>
      </div>
    )
  }

  if (job?.status === "completed" && job.downloadUrl) {
    return (
      <div className="flex flex-col gap-3">
        <p role="status" className="flex items-center gap-2 text-xs">
          <CheckCircle2Icon className="size-4 text-primary" aria-hidden />
          Your video is ready. It will be deleted from the server after 24 hours.
        </p>
        <DialogFooter>
          <Button variant="outline" onClick={() => setRenderJobId(null)}>
            New export
          </Button>
          <Button nativeButton={false} render={<a href={apiUrl(job.downloadUrl)} download />}>
            <DownloadIcon /> Download MP4
          </Button>
        </DialogFooter>
      </div>
    )
  }

  const startError = start.error?.message ?? null
  const previous =
    job?.status === "failed"
      ? (job.error?.message ?? "The export failed.")
      : job?.status === "cancelled"
        ? "Export cancelled."
        : null

  return (
    <div className="flex flex-col gap-3">
      {project.ok ? (
        <Summary request={project.request} />
      ) : (
        <p className="text-xs text-muted-foreground">{blockerMessage(project.reason)}</p>
      )}
      <p className="rounded-md bg-muted p-2 text-[11px] text-muted-foreground">
        Only share videos of music you have the rights to use.
      </p>
      {(startError || previous) && (
        <p role="alert" className="flex items-start gap-1.5 text-xs text-destructive">
          <AlertCircleIcon className="mt-0.5 size-3.5 shrink-0" aria-hidden />
          {startError ?? previous}
        </p>
      )}
      <DialogFooter>
        <Button
          disabled={!project.ok || start.isPending}
          onClick={() => project.ok && start.mutate(project.request)}
        >
          {start.isPending ? <Loader2Icon className="animate-spin" /> : <FilmIcon />}
          {previous ? "Try again" : "Start export"}
        </Button>
      </DialogFooter>
    </div>
  )
}

function Summary({ request }: { request: RenderRequest }) {
  const preset = getPreset(request.output.preset as PresetId)
  const { clip, output, offsetMs } = request
  return (
    <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-xs">
      <dt className="text-muted-foreground">Size</dt>
      <dd>
        {preset.label} {preset.aspect} · {output.width}×{output.height} · {output.fps} fps
      </dd>
      <dt className="text-muted-foreground">Clip</dt>
      <dd className="tabular-nums">
        {formatTime(clip.startMs)} – {formatTime(clip.endMs)} ({formatTime(clip.endMs - clip.startMs)})
      </dd>
      <dt className="text-muted-foreground">Effect</dt>
      <dd className="capitalize">
        {request.defaultEffect.motion === "none" ? "No motion" : request.defaultEffect.motion}
        {request.defaultEffect.enterMs || request.defaultEffect.exitMs ? " · fade" : ""}
      </dd>
      <dt className="text-muted-foreground">Nudge</dt>
      <dd className="tabular-nums">{offsetMs === 0 ? "None" : `${offsetMs > 0 ? "+" : ""}${offsetMs} ms`}</dd>
    </dl>
  )
}
