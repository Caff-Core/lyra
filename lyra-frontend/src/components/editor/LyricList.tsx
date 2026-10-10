import { useEffect, useRef } from "react"
import { MusicIcon } from "lucide-react"

import { ScrollArea } from "@/components/ui/scroll-area"
import type { LyricEvent } from "@/lib/api"
import { eventDisplayStartMs, formatTime, type Clip } from "@/lib/timing"
import { cn } from "@/lib/utils"
import { useEditorStore } from "@/stores/editorStore"
import { usePlayerStore } from "@/stores/playerStore"

interface LyricListProps {
  events: readonly LyricEvent[]
  isLoading: boolean
}

function inClip(event: LyricEvent, clip: Clip | null, offsetMs: number): boolean {
  if (!clip) return true
  const start = event.startMs - offsetMs
  const end = event.endMs - offsetMs
  return end > clip.startMs && start < clip.endMs
}

export function LyricList({ events, isLoading }: LyricListProps) {
  const activeIndex = usePlayerStore((s) => s.activeIndex)
  const seek = usePlayerStore((s) => s.seek)
  const offsetMs = useEditorStore((s) => s.offsetMs)
  const clip = useEditorStore((s) => s.clip)
  const activeRef = useRef<HTMLLIElement>(null)

  useEffect(() => {
    const reduceMotion = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches
    activeRef.current?.scrollIntoView?.({ block: "center", behavior: reduceMotion ? "auto" : "smooth" })
  }, [activeIndex])

  if (events.length === 0) {
    return (
      <div className="flex h-full flex-col items-center justify-center gap-2 p-6 text-center text-xs text-muted-foreground">
        <MusicIcon className="size-5" aria-hidden />
        {isLoading ? "Loading lyrics…" : "Upload an .lrc file to see the lyrics here."}
      </div>
    )
  }

  return (
    <ScrollArea className="h-full">
      <ol aria-label="Lyrics" className="flex flex-col gap-0.5 p-2">
        {events.map((event, index) => {
          const active = index === activeIndex
          const isBreak = event.text === ""
          const displayStart = eventDisplayStartMs(event, offsetMs)
          return (
            <li key={event.id} ref={active ? activeRef : undefined}>
              <button
                type="button"
                onClick={() => seek(displayStart)}
                aria-current={active ? "true" : undefined}
                className={cn(
                  "flex w-full items-baseline gap-3 rounded-md border-l-2 border-transparent px-2 py-1.5 text-left text-xs transition-colors",
                  "hover:bg-muted focus-visible:ring-2 focus-visible:ring-ring/30 focus-visible:outline-none",
                  active && "border-primary bg-primary/10 font-semibold",
                  !inClip(event, clip, offsetMs) && "opacity-40"
                )}
              >
                <span className="w-12 shrink-0 text-muted-foreground tabular-nums">{formatTime(displayStart)}</span>
                <span className={cn(isBreak && "text-muted-foreground italic")}>
                  {isBreak ? "(break)" : event.text}
                </span>
                {active && <span className="sr-only">(now playing)</span>}
              </button>
            </li>
          )
        })}
      </ol>
    </ScrollArea>
  )
}
