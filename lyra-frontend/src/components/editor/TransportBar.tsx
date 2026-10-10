import { PauseIcon, PlayIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Slider } from "@/components/ui/slider"
import { formatTime } from "@/lib/timing"
import { usePlayerStore } from "@/stores/playerStore"

export function TransportBar({ durationMs }: { durationMs: number | null }) {
  const isPlaying = usePlayerStore((s) => s.isPlaying)
  const currentTimeMs = usePlayerStore((s) => s.currentTimeMs)
  const toggle = usePlayerStore((s) => s.toggle)
  const seek = usePlayerStore((s) => s.seek)
  const disabled = durationMs === null

  return (
    <div className="flex items-center gap-3">
      <Button
        size="icon-lg"
        onClick={toggle}
        disabled={disabled}
        aria-label={isPlaying ? "Pause (Space)" : "Play (Space)"}
      >
        {isPlaying ? <PauseIcon /> : <PlayIcon />}
      </Button>
      <span className="w-16 text-right text-xs tabular-nums" aria-label="Current time">
        {formatTime(currentTimeMs)}
      </span>
      <Slider
        className="flex-1"
        min={0}
        max={durationMs ?? 1}
        step={10}
        largeStep={5000}
        value={Math.min(currentTimeMs, durationMs ?? 0)}
        onValueChange={(value) => seek(value as number)}
        disabled={disabled}
        thumbLabels={["Seek"]}
        formatValueText={(value) => formatTime(value)}
      />
      <span className="w-16 text-xs text-muted-foreground tabular-nums" aria-label="Duration">
        {durationMs === null ? "--:--" : formatTime(durationMs)}
      </span>
    </div>
  )
}
