/**
 * Pure timing helpers. All times are milliseconds in source (song) time.
 * Animation contract v1 §1-§2 (docs/animation-contract/v1.md); mirrored by
 * lyra-backend/app/services/contract.py and checked by goldenVectors.test.ts.
 */

export interface TimedEvent {
  id: string
  startMs: number
  endMs: number
  text: string
}

export interface Clip {
  startMs: number
  endMs: number
}

/** Mirrors backend LYRA_MAX_CLIP_DURATION_S default; the render API re-validates. */
export const MAX_CLIP_MS = 300_000
/** Mirrors backend MIN_CLIP_MS (app/models/render.py). */
export const MIN_CLIP_MS = 500
export const OFFSET_LIMIT_MS = 5_000

/** The only rounding in the contract (Math.round agrees; Python's round() does not). */
export function roundHalfUp(x: number): number {
  return Math.floor(x + 0.5)
}

export function frameCount(clipStartMs: number, clipEndMs: number, fps: number): number {
  return Math.max(1, roundHalfUp(((clipEndMs - clipStartMs) * fps) / 1000))
}

export function frameSourceTimeMs(clipStartMs: number, frame: number, fps: number): number {
  return clipStartMs + (frame * 1000) / fps
}

/**
 * Index of the event visible at `timeMs`, or -1.
 * Positive `offsetMs` shows lyrics earlier (same convention as LRC [offset:]),
 * so an event is active when start <= time + offset < end.
 * Breaks (empty text) are returned like any event; callers decide how to show them.
 */
export function findActiveEventIndex(
  events: readonly TimedEvent[],
  timeMs: number,
  offsetMs = 0
): number {
  const t = timeMs + offsetMs
  // Last event with startMs <= t (binary search; events are sorted).
  let lo = 0
  let hi = events.length - 1
  let found = -1
  while (lo <= hi) {
    const mid = (lo + hi) >> 1
    if (events[mid].startMs <= t) {
      found = mid
      lo = mid + 1
    } else {
      hi = mid - 1
    }
  }
  if (found === -1 || t >= events[found].endMs) return -1
  return found
}

/** Source time at which an event becomes visible, after the offset nudge. */
export function eventDisplayStartMs(event: TimedEvent, offsetMs: number): number {
  return Math.max(0, event.startMs - offsetMs)
}

export type ClipError =
  | "start-negative"
  | "end-before-start"
  | "end-after-duration"
  | "too-short"
  | "too-long"

export function validateClip(
  clip: Clip,
  durationMs: number,
  maxClipMs = MAX_CLIP_MS
): ClipError | null {
  if (clip.startMs < 0) return "start-negative"
  if (clip.endMs <= clip.startMs) return "end-before-start"
  if (clip.endMs > durationMs) return "end-after-duration"
  if (clip.endMs - clip.startMs < MIN_CLIP_MS) return "too-short"
  if (clip.endMs - clip.startMs > maxClipMs) return "too-long"
  return null
}

export const CLIP_ERROR_MESSAGES: Record<ClipError, string> = {
  "start-negative": "Start can't be before 0:00.",
  "end-before-start": "End must be after start.",
  "end-after-duration": "End can't be past the end of the song.",
  "too-short": `Clips must be at least ${MIN_CLIP_MS / 1000} s long.`,
  "too-long": `Clips can be at most ${MAX_CLIP_MS / 60_000} minutes long.`,
}

export function defaultClip(durationMs: number, maxClipMs = MAX_CLIP_MS): Clip {
  return { startMs: 0, endMs: Math.min(durationMs, maxClipMs) }
}

export function clamp(value: number, min: number, max: number): number {
  return Math.min(max, Math.max(min, value))
}

/** 83456 -> "1:23.45" (centiseconds, truncated). */
export function formatTime(ms: number): string {
  const safe = Math.max(0, Math.floor(ms))
  const minutes = Math.floor(safe / 60_000)
  const seconds = Math.floor((safe % 60_000) / 1000)
  const centis = Math.floor((safe % 1000) / 10)
  return `${minutes}:${String(seconds).padStart(2, "0")}.${String(centis).padStart(2, "0")}`
}

/**
 * Parse "m:ss", "m:ss.xx", "ss", "ss.x" into ms. Returns null when invalid.
 * Fractions are truncated to ms, matching the LRC parser.
 */
export function parseTime(input: string): number | null {
  const match = /^\s*(?:(\d+):)?(\d+)(?:\.(\d+))?\s*$/.exec(input)
  if (!match) return null
  const [, minutes, seconds, fraction] = match
  if (minutes !== undefined && Number(seconds) >= 60) return null
  const millis = Number((fraction ?? "0").padEnd(3, "0").slice(0, 3))
  return (Number(minutes ?? 0) * 60 + Number(seconds)) * 1000 + millis
}
