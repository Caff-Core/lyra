/** Animation contract v1 §3 scaling (docs/animation-contract/v1.md). */

import { roundHalfUp } from "@/lib/timing"

export const REFERENCE_SHORT_SIDE = 1080
export const DEFAULT_FONT_SIZE = 68

/** `fontSize` is px at a 1080 short side; scales with the output. */
export function fontSizePx(fontSize: number, width: number, height: number): number {
  return Math.max(1, roundHalfUp((fontSize * Math.min(width, height)) / REFERENCE_SHORT_SIDE))
}
