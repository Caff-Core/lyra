import presetsJson from "@shared/output-presets.json"
import { z } from "zod"

/** Output presets (ADR 0009). Single source of truth: shared/output-presets.json. */

export type PresetId = "desktop" | "mobile" | "square" | "portrait"
export type Tier = "1080p" | "720p"

export interface OutputPreset {
  id: PresetId
  label: string
  aspect: string
  useCase: string
  tiers: Record<Tier, readonly [number, number]>
}

export interface OutputSettings {
  preset: PresetId
  tier: Tier
  width: number
  height: number
  fps: number
}

export const TIERS: readonly Tier[] = ["1080p", "720p"]

const dimensions = z.tuple([z.number().int().positive(), z.number().int().positive()])
const presetsFileSchema = z.object({
  version: z.literal(1),
  fps: z.number().int().positive(),
  defaultPreset: z.enum(["desktop", "mobile", "square", "portrait"]),
  defaultTier: z.enum(["1080p", "720p"]),
  presets: z.array(
    z.object({
      id: z.enum(["desktop", "mobile", "square", "portrait"]),
      label: z.string(),
      aspect: z.string(),
      useCase: z.string(),
      tiers: z.object({ "1080p": dimensions, "720p": dimensions }),
    })
  ),
})

// Fails fast if the shared contract file drifts from what this code expects.
const presetsFile = presetsFileSchema.parse(presetsJson)

export const OUTPUT_PRESETS: readonly OutputPreset[] = presetsFile.presets
export const OUTPUT_FPS = presetsFile.fps

export function getPreset(id: PresetId): OutputPreset {
  const preset = OUTPUT_PRESETS.find((p) => p.id === id)
  if (!preset) throw new Error(`Unknown output preset: ${id}`)
  return preset
}

export function resolveOutput(preset: PresetId, tier: Tier): OutputSettings {
  const [width, height] = getPreset(preset).tiers[tier]
  return { preset, tier, width, height, fps: OUTPUT_FPS }
}

export const DEFAULT_OUTPUT = resolveOutput(presetsFile.defaultPreset, presetsFile.defaultTier)
