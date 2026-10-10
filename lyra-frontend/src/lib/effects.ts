/**
 * Effect evaluation, animation contract v1 §4-§5 (docs/animation-contract/v1.md).
 * Mirrored by lyra-backend/app/services/effects.py; both are checked against
 * shared/golden-vectors.json.
 */

export type Motion = "none" | "wave" | "wobble"

export interface EffectParams {
  motion: Motion
  intensity: number
  speed: number
  enterMs: number
  exitMs: number
}

export interface EffectState {
  opacity: number
  /** Radians, clockwise-positive on screen. */
  rotation: number
  dx: number
  dy: number
  glyphDy: number[]
}

export const DEFAULT_EFFECT: EffectParams = {
  motion: "none",
  intensity: 0.35,
  speed: 1,
  enterMs: 250,
  exitMs: 250,
}

export const EFFECT_LIMITS = {
  intensity: { min: 0, max: 1 },
  speed: { min: 0.25, max: 3 },
  fadeMs: { min: 0, max: 2000 },
} as const

const WAVE_AMPLITUDE_EM = 0.25
const WAVE_BASE_HZ = 1.0
const WAVE_PHASE_STEP_RAD = 0.5
const WOBBLE_MAX_ANGLE_RAD = (6 * Math.PI) / 180
const WOBBLE_SWAY_EM = 0.08
const WOBBLE_BASE_HZ = 0.8

export function smoothstep(x: number): number {
  const c = Math.min(1, Math.max(0, x))
  return c * c * (3 - 2 * c)
}

export function evaluateEffect(
  effect: EffectParams,
  startMs: number,
  endMs: number,
  timeMs: number,
  offsetMs: number,
  fontPx: number,
  glyphCount: number
): EffectState {
  const u = timeMs + offsetMs
  if (!(startMs <= u && u < endMs)) {
    return { opacity: 0, rotation: 0, dx: 0, dy: 0, glyphDy: new Array<number>(glyphCount).fill(0) }
  }
  const elapsed = u - startMs
  const remaining = endMs - u
  const entry = effect.enterMs > 0 ? elapsed / effect.enterMs : 1
  const leave = effect.exitMs > 0 ? remaining / effect.exitMs : 1
  const opacity = smoothstep(Math.min(entry, leave))

  const s = elapsed / 1000
  let rotation = 0
  let dx = 0
  let glyphDy = new Array<number>(glyphCount).fill(0)
  if (effect.motion === "wave") {
    const amplitude = effect.intensity * WAVE_AMPLITUDE_EM * fontPx
    const omega = 2 * Math.PI * WAVE_BASE_HZ * effect.speed
    glyphDy = glyphDy.map((_, g) => amplitude * Math.sin(omega * s + g * WAVE_PHASE_STEP_RAD))
  } else if (effect.motion === "wobble") {
    const phase = Math.sin(2 * Math.PI * WOBBLE_BASE_HZ * effect.speed * s)
    rotation = effect.intensity * WOBBLE_MAX_ANGLE_RAD * phase
    dx = effect.intensity * WOBBLE_SWAY_EM * fontPx * phase
  }
  return { opacity, rotation, dx, dy: 0, glyphDy }
}

/** Contract §3.4: code points across lines joined by single spaces. */
export function glyphCount(lines: readonly string[]): number {
  return lines.reduce((sum, line) => sum + Array.from(line).length, 0) + Math.max(0, lines.length - 1)
}
