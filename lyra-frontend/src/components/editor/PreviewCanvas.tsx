import { useEffect, useRef, useState } from "react"

import type { LyricEvent } from "@/lib/api"
import { loadLyricFont } from "@/lib/fonts"
import { DEFAULT_STYLE, FrameDrawer, type FrameInput } from "@/lib/frame"
import { useEditorStore } from "@/stores/editorStore"
import { usePlayerStore } from "@/stores/playerStore"

/**
 * Canvas preview at full output resolution (scaled with CSS), drawn per the
 * animation contract from the audio clock. While playing, every animation frame
 * reads audio.currentTime; while paused, it redraws only when something changes.
 */
export function PreviewCanvas({ events }: { events: readonly LyricEvent[] }) {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const drawerRef = useRef(new FrameDrawer())
  const [fontReady, setFontReady] = useState(false)

  const output = useEditorStore((s) => s.output)
  const offsetMs = useEditorStore((s) => s.offsetMs)
  const defaultEffect = useEditorStore((s) => s.defaultEffect)
  const lineOverrides = useEditorStore((s) => s.lineOverrides)
  const isPlaying = usePlayerStore((s) => s.isPlaying)
  const activeIndex = usePlayerStore((s) => s.activeIndex)
  const activeText = activeIndex >= 0 ? events[activeIndex]?.text : ""

  useEffect(() => {
    let cancelled = false
    loadLyricFont()
      .catch(() => undefined) // Fall back to the browser default rather than a blank preview.
      .then(() => !cancelled && setFontReady(true))
    return () => {
      cancelled = true
    }
  }, [])

  useEffect(() => {
    const canvas = canvasRef.current
    const ctx = canvas?.getContext("2d")
    if (!canvas || !ctx) return
    const input: FrameInput = {
      width: output.width,
      height: output.height,
      events,
      offsetMs,
      style: DEFAULT_STYLE,
      defaultEffect,
      lineOverrides,
    }
    const now = () => {
      const audio = usePlayerStore.getState().audio
      return audio ? audio.currentTime * 1000 : usePlayerStore.getState().currentTimeMs
    }
    const draw = () => {
      if (fontReady) drawerRef.current.draw(ctx, input, now())
      else {
        ctx.fillStyle = DEFAULT_STYLE.backgroundColor
        ctx.fillRect(0, 0, input.width, input.height)
      }
    }

    draw()
    if (isPlaying) {
      let frame = requestAnimationFrame(function loop() {
        draw()
        frame = requestAnimationFrame(loop)
      })
      return () => cancelAnimationFrame(frame)
    }
    // Paused: redraw after seeks (currentTimeMs changes on seek/timeupdate).
    return usePlayerStore.subscribe((state, prev) => {
      if (state.currentTimeMs !== prev.currentTimeMs) draw()
    })
  }, [events, offsetMs, defaultEffect, lineOverrides, output, isPlaying, fontReady])

  return (
    // Size container: the canvas is the largest box of the preset's aspect that fits.
    <div className="flex h-full min-h-48 w-full items-center justify-center [container-type:size]">
      <canvas
        ref={canvasRef}
        width={output.width}
        height={output.height}
        role="img"
        aria-label={`Preview, ${output.width} by ${output.height}${activeText ? `: ${activeText}` : ""}`}
        className="rounded-md shadow-lg ring-1 ring-foreground/10"
        style={{
          aspectRatio: `${output.width} / ${output.height}`,
          width: `min(100cqw, calc(100cqh * ${output.width} / ${output.height}))`,
        }}
      />
    </div>
  )
}
