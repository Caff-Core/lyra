/** Animation contract v1 §3 (docs/animation-contract/v1.md). */

import { roundHalfUp } from "@/lib/timing"

export const REFERENCE_SHORT_SIDE = 1080
export const DEFAULT_FONT_SIZE = 68
export const MARGIN_X_RATIO = 0.08
export const MAX_TEXT_HEIGHT_RATIO = 0.8
export const LINE_HEIGHT = 1.25
export const SHRINK_STEP = 0.9
export const MIN_FONT_RATIO = 0.5
/** CSS family name the bundled TTF is registered under (see fonts.ts). */
export const FONT_FAMILY = "Lyra Inter"

export type TextAlign = "left" | "center" | "right"

/** `fontSize` is px at a 1080 short side; scales with the output. */
export function fontSizePx(fontSize: number, width: number, height: number): number {
  return Math.max(1, roundHalfUp((fontSize * Math.min(width, height)) / REFERENCE_SHORT_SIDE))
}

export function cssFont(px: number): string {
  return `${px}px "${FONT_FAMILY}"`
}

/** Anything that can measure text at the current font (a CanvasRenderingContext2D). */
export interface Measurer {
  font: string
  measureText(text: string): { width: number }
}

/** Greedy word wrap; words wider than a line are split by code point (§3.2). */
export function wrap(text: string, measure: (s: string) => number, maxWidth: number): string[] {
  const lines: string[] = []
  let current = ""
  for (const original of text.split(/\s+/).filter(Boolean)) {
    const candidate = current ? `${current} ${original}` : original
    if (measure(candidate) <= maxWidth) {
      current = candidate
      continue
    }
    if (current) lines.push(current)
    let word = Array.from(original)
    while (measure(word.join("")) > maxWidth && word.length > 1) {
      let cut = word.length - 1
      while (cut > 1 && measure(word.slice(0, cut).join("")) > maxWidth) cut -= 1
      lines.push(word.slice(0, cut).join(""))
      word = word.slice(cut)
    }
    current = word.join("")
  }
  if (current) lines.push(current)
  return lines
}

export interface TextBlock {
  lines: string[]
  fontPx: number
  lineHeight: number
}

/** Wrap within the side margins; shrink until the block fits vertically (§3.2). */
export function layoutText(
  ctx: Measurer,
  text: string,
  width: number,
  height: number,
  fontSize = DEFAULT_FONT_SIZE
): TextBlock {
  const maxWidth = width * (1 - 2 * MARGIN_X_RATIO)
  const maxHeight = height * MAX_TEXT_HEIGHT_RATIO
  const base = fontSizePx(fontSize, width, height)
  let size = base
  for (;;) {
    ctx.font = cssFont(size)
    const lines = wrap(text, (s) => ctx.measureText(s).width, maxWidth)
    const lineHeight = size * LINE_HEIGHT
    const fits = lines.length * lineHeight <= maxHeight
    const next = Math.floor(size * SHRINK_STEP)
    if (fits || next < base * MIN_FONT_RATIO) return { lines, fontPx: size, lineHeight }
    size = next
  }
}

/** Left edge of a line for the given alignment (§3.3). */
export function lineX(lineWidth: number, align: TextAlign, width: number): number {
  const margin = MARGIN_X_RATIO * width
  if (align === "left") return margin
  if (align === "right") return width - margin - lineWidth
  return (width - lineWidth) / 2
}
