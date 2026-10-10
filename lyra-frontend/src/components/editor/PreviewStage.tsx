import { usePlayerStore } from "@/stores/playerStore"
import { useEditorStore } from "@/stores/editorStore"
import type { LyricEvent } from "@/lib/api"

/**
 * Placeholder preview at the selected aspect ratio, showing the active line.
 * Replaced by the Canvas renderer in step 9 (docs/plan).
 */
export function PreviewStage({ events }: { events: readonly LyricEvent[] }) {
  const output = useEditorStore((s) => s.output)
  const activeIndex = usePlayerStore((s) => s.activeIndex)
  const text = activeIndex >= 0 ? events[activeIndex]?.text : ""

  return (
    // Size container: the stage is the largest box of the preset's aspect that fits.
    <div className="flex h-full min-h-48 w-full items-center justify-center [container-type:size]">
      <div
        role="img"
        aria-label={`Preview, ${output.width} by ${output.height}${text ? `: ${text}` : ""}`}
        className="flex items-center justify-center overflow-hidden rounded-md bg-zinc-900 px-[6%] text-center text-white shadow-lg ring-1 ring-foreground/10"
        style={{
          aspectRatio: `${output.width} / ${output.height}`,
          width: `min(100cqw, calc(100cqh * ${output.width} / ${output.height}))`,
        }}
      >
        <p className="text-balance text-[clamp(0.8rem,4.5cqmin,2.5rem)] font-semibold">{text}</p>
      </div>
    </div>
  )
}
