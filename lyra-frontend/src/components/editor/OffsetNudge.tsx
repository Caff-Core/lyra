import { RotateCcwIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Card, CardAction, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Slider } from "@/components/ui/slider"
import { OFFSET_LIMIT_MS } from "@/lib/timing"
import { useEditorStore } from "@/stores/editorStore"

function describe(offsetMs: number): string {
  if (offsetMs === 0) return "In sync with the file"
  const seconds = (Math.abs(offsetMs) / 1000).toFixed(2)
  return offsetMs > 0 ? `Lyrics ${seconds}s earlier` : `Lyrics ${seconds}s later`
}

/** Project-level timing nudge (ADR 0006). Positive = lyrics earlier. */
export function OffsetNudge() {
  const offsetMs = useEditorStore((s) => s.offsetMs)
  const setOffsetMs = useEditorStore((s) => s.setOffsetMs)

  return (
    <Card size="sm">
      <CardHeader>
        <CardTitle>Timing nudge</CardTitle>
        <CardDescription aria-live="polite">{describe(offsetMs)}</CardDescription>
        <CardAction>
          <Button
            variant="ghost"
            size="icon-xs"
            aria-label="Reset timing nudge"
            disabled={offsetMs === 0}
            onClick={() => setOffsetMs(0)}
          >
            <RotateCcwIcon />
          </Button>
        </CardAction>
      </CardHeader>
      <CardContent className="flex flex-col gap-1">
        <Slider
          min={-OFFSET_LIMIT_MS}
          max={OFFSET_LIMIT_MS}
          step={50}
          largeStep={500}
          value={offsetMs}
          onValueChange={(value) => setOffsetMs(value as number)}
          thumbLabels={["Timing nudge"]}
          formatValueText={(value) => describe(value)}
        />
        <div className="flex justify-between text-[10px] text-muted-foreground">
          <span>Later</span>
          <span>Earlier</span>
        </div>
      </CardContent>
    </Card>
  )
}
