/**
 * Draws one preview frame per animation contract v1 §6. Pure function of
 * (project, time): nothing is carried between frames.
 */

import type { LyricEvent } from "@/lib/api"
import { evaluateEffect, glyphCount, type EffectParams } from "@/lib/effects"
import { cssFont, layoutText, lineX, type TextAlign } from "@/lib/layout"
import { findActiveEventIndex } from "@/lib/timing"

export interface FrameStyle {
  backgroundColor: string
  textColor: string
  fontSize: number
  verticalPosition: number
  textAlign: TextAlign
}

export const DEFAULT_STYLE: FrameStyle = {
  backgroundColor: "#111827",
  textColor: "#FFFFFF",
  fontSize: 68,
  verticalPosition: 0.5,
  textAlign: "center",
}

export interface FrameInput {
  width: number
  height: number
  events: readonly LyricEvent[]
  offsetMs: number
  style: FrameStyle
  defaultEffect: EffectParams
  lineOverrides: Readonly<Record<string, EffectParams>>
}

interface LaidOut {
  key: string
  lines: string[]
  chars: string[][]
  fontPx: number
  lineXs: number[]
  baselines: number[]
  glyphXs: number[][]
  glyphCount: number
}

/** Layout is time-independent, so it is cached per event and size. */
export class FrameDrawer {
  private cache: LaidOut | null = null

  draw(ctx: CanvasRenderingContext2D, input: FrameInput, timeMs: number): void {
    const { width, height, events, offsetMs, style } = input
    ctx.setTransform(1, 0, 0, 1, 0, 0)
    ctx.globalAlpha = 1
    ctx.fillStyle = style.backgroundColor
    ctx.fillRect(0, 0, width, height)

    const index = findActiveEventIndex(events, timeMs, offsetMs)
    if (index < 0 || !events[index].text) return
    const event = events[index]
    const layout = this.layout(ctx, input, event)
    const effect = input.lineOverrides[event.id] ?? input.defaultEffect
    const state = evaluateEffect(effect, event.startMs, event.endMs, timeMs, offsetMs, layout.fontPx, layout.glyphCount)

    const cx = width / 2
    const cy = style.verticalPosition * height
    ctx.translate(cx + state.dx, cy + state.dy)
    ctx.rotate(state.rotation) // Canvas is clockwise-positive, like the contract.
    ctx.translate(-cx, -cy)
    ctx.globalAlpha = state.opacity
    ctx.fillStyle = style.textColor
    ctx.font = cssFont(layout.fontPx)
    ctx.textBaseline = "alphabetic"
    ctx.textAlign = "left"

    if (state.glyphDy.some((dy) => dy !== 0)) {
      let g = 0
      layout.chars.forEach((chars, k) => {
        chars.forEach((char, j) => {
          ctx.fillText(char, layout.glyphXs[k][j], layout.baselines[k] + state.glyphDy[g])
          g += 1
        })
        g += 1 // the joining space between lines (§3.4)
      })
    } else {
      layout.lines.forEach((line, k) => ctx.fillText(line, layout.lineXs[k], layout.baselines[k]))
    }
  }

  private layout(ctx: CanvasRenderingContext2D, input: FrameInput, event: LyricEvent): LaidOut {
    const { width, height, style } = input
    const key = `${event.id}|${event.text}|${width}x${height}|${style.fontSize}|${style.verticalPosition}|${style.textAlign}`
    if (this.cache?.key === key) return this.cache

    const block = layoutText(ctx, event.text, width, height, style.fontSize)
    ctx.font = cssFont(block.fontPx)
    const metrics = ctx.measureText("Hxg")
    const ascent = metrics.fontBoundingBoxAscent
    const descent = metrics.fontBoundingBoxDescent
    const cy = style.verticalPosition * height
    const n = block.lines.length
    const chars = block.lines.map((line) => Array.from(line))
    const lineXs = block.lines.map((line) => lineX(ctx.measureText(line).width, style.textAlign, width))
    const baselines = block.lines.map((_, k) => cy + (k - (n - 1) / 2) * block.lineHeight + (ascent - descent) / 2)
    const glyphXs = chars.map((cs, k) => cs.map((_, j) => lineXs[k] + ctx.measureText(cs.slice(0, j).join("")).width))
    this.cache = {
      key,
      lines: block.lines,
      chars,
      fontPx: block.fontPx,
      lineXs,
      baselines,
      glyphXs,
      glyphCount: glyphCount(block.lines),
    }
    return this.cache
  }
}
