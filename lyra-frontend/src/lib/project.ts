import type { RenderRequest } from "@/lib/api"
import type { EffectParams } from "@/lib/effects"
import type { OutputSettings } from "@/lib/presets"
import { validateClip, type Clip, type ClipError } from "@/lib/timing"

export interface ProjectSnapshot {
  audioId: string | null
  audioDurationMs: number | null
  lyricsId: string | null
  clip: Clip | null
  offsetMs: number
  output: OutputSettings
  defaultEffect: EffectParams
  lineOverrides: Record<string, EffectParams>
}

export type ExportBlocker = "no-audio" | "no-lyrics" | ClipError

export const EXPORT_BLOCKER_MESSAGES: Record<"no-audio" | "no-lyrics", string> = {
  "no-audio": "Upload audio first.",
  "no-lyrics": "Upload an .lrc file first.",
}

/** Build the render request, or say why the project can't be exported yet. */
export function buildRenderRequest(
  project: ProjectSnapshot
): { ok: true; request: RenderRequest } | { ok: false; reason: ExportBlocker } {
  const { audioId, audioDurationMs, lyricsId, clip, offsetMs, output, defaultEffect, lineOverrides } = project
  if (!audioId || audioDurationMs === null || !clip) return { ok: false, reason: "no-audio" }
  if (!lyricsId) return { ok: false, reason: "no-lyrics" }
  const clipError = validateClip(clip, audioDurationMs)
  if (clipError) return { ok: false, reason: clipError }
  return {
    ok: true,
    request: {
      audioId,
      lyricsId,
      clip: { startMs: Math.round(clip.startMs), endMs: Math.round(clip.endMs) },
      offsetMs,
      output: { ...output },
      defaultEffect: { ...defaultEffect },
      lineOverrides: { ...lineOverrides },
    },
  }
}
