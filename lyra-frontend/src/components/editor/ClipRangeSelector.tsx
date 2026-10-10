import { useState } from "react"
import { ArrowLeftToLineIcon, ArrowRightToLineIcon, PlayIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Slider } from "@/components/ui/slider"
import { CLIP_ERROR_MESSAGES, formatTime, parseTime, validateClip, type Clip } from "@/lib/timing"
import { useEditorStore } from "@/stores/editorStore"
import { usePlayerStore } from "@/stores/playerStore"

/** Selects the exported range, in source time (docs/glossary: Clip). */
export function ClipRangeSelector({ durationMs }: { durationMs: number }) {
  const clip = useEditorStore((s) => s.clip)
  const setClip = useEditorStore((s) => s.setClip)
  const playRange = usePlayerStore((s) => s.playRange)
  if (!clip) return null

  const error = validateClip(clip, durationMs)
  const playheadMs = () => Math.round(usePlayerStore.getState().currentTimeMs)

  return (
    <div className="flex flex-col gap-3">
      <div className="flex flex-wrap items-end gap-3">
        <TimeField
          id="clip-start"
          label="Clip start"
          valueMs={clip.startMs}
          onCommit={(startMs) => setClip({ ...clip, startMs })}
        />
        <Button
          variant="outline"
          size="sm"
          onClick={() => setClip({ ...clip, startMs: playheadMs() })}
        >
          <ArrowLeftToLineIcon /> Start at playhead
        </Button>
        <TimeField
          id="clip-end"
          label="Clip end"
          valueMs={clip.endMs}
          onCommit={(endMs) => setClip({ ...clip, endMs })}
        />
        <Button variant="outline" size="sm" onClick={() => setClip({ ...clip, endMs: playheadMs() })}>
          <ArrowRightToLineIcon /> End at playhead
        </Button>
        <Button
          variant="secondary"
          size="sm"
          disabled={error !== null}
          onClick={() => playRange(clip.startMs, clip.endMs)}
        >
          <PlayIcon /> Play clip
        </Button>
        <span className="ml-auto text-xs text-muted-foreground tabular-nums">
          Length {formatTime(Math.max(0, clip.endMs - clip.startMs))}
        </span>
      </div>
      <Slider
        min={0}
        max={durationMs}
        step={10}
        largeStep={1000}
        minStepsBetweenValues={10}
        value={[clip.startMs, clip.endMs]}
        onValueChange={(value) => {
          const [startMs, endMs] = value as number[]
          setClip({ startMs, endMs } satisfies Clip)
        }}
        thumbLabels={["Clip start", "Clip end"]}
        formatValueText={(value) => formatTime(value)}
      />
      {error && (
        <p role="alert" className="text-xs text-destructive">
          {CLIP_ERROR_MESSAGES[error]}
        </p>
      )}
    </div>
  )
}

interface TimeFieldProps {
  id: string
  label: string
  valueMs: number
  onCommit: (ms: number) => void
}

/** Free-text m:ss.xx input; commits on blur or Enter, Escape reverts. */
function TimeField({ id, label, valueMs, onCommit }: TimeFieldProps) {
  // null = not editing: show the store value, so external changes appear immediately.
  const [draft, setDraft] = useState<string | null>(null)
  const [invalid, setInvalid] = useState(false)

  const commit = () => {
    if (draft === null) return
    const parsed = parseTime(draft)
    if (parsed === null) {
      setInvalid(true)
      return
    }
    setInvalid(false)
    setDraft(null)
    onCommit(parsed)
  }

  return (
    <div className="flex flex-col gap-1">
      <Label htmlFor={id}>{label}</Label>
      <Input
        id={id}
        className="w-24 tabular-nums"
        value={draft ?? formatTime(valueMs)}
        aria-invalid={invalid}
        aria-describedby={invalid ? `${id}-error` : undefined}
        onChange={(e) => setDraft(e.target.value)}
        onBlur={commit}
        onKeyDown={(e) => {
          if (e.key === "Enter") commit()
          if (e.key === "Escape") {
            setDraft(null)
            setInvalid(false)
          }
        }}
      />
      {invalid && (
        <span id={`${id}-error`} className="text-[10px] text-destructive">
          Use m:ss.xx
        </span>
      )}
    </div>
  )
}
