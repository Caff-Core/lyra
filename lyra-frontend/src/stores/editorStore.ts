import { create } from "zustand"

import type { AudioAsset, LyricsAsset } from "@/lib/api"
import { DEFAULT_EFFECT, type EffectParams } from "@/lib/effects"
import { DEFAULT_OUTPUT, resolveOutput, type OutputSettings, type PresetId, type Tier } from "@/lib/presets"
import { defaultClip, type Clip } from "@/lib/timing"

/**
 * The project (see docs/glossary): browser-only editor state sent to the render API.
 * Playback state lives in playerStore so it can change often without touching this.
 */

export type UploadStatus = "uploading" | "ready" | "error"

export interface AudioSlot {
  fileName: string
  /** Local object URL; the browser plays the user's own file (ADR 0013). */
  objectUrl: string
  status: UploadStatus
  progress: number
  asset: AudioAsset | null
  error: string | null
}

export interface LyricsSlot {
  fileName: string
  status: UploadStatus
  asset: LyricsAsset | null
  error: string | null
}

interface EditorState {
  audio: AudioSlot | null
  lyrics: LyricsSlot | null
  clip: Clip | null
  offsetMs: number
  output: OutputSettings
  /** Effect for every line without an override (contract v1 §4). */
  defaultEffect: EffectParams
  /** Per-event effect replacing the default, keyed by event id. */
  lineOverrides: Record<string, EffectParams>
  /** Latest export job; kept here so closing the dialog doesn't lose it. */
  renderJobId: string | null

  startAudioUpload: (file: File) => void
  setAudioProgress: (progress: number) => void
  audioUploaded: (asset: AudioAsset) => void
  audioFailed: (message: string) => void
  clearAudio: () => void

  startLyricsUpload: (file: File) => void
  lyricsUploaded: (asset: LyricsAsset) => void
  lyricsFailed: (message: string) => void
  clearLyrics: () => void

  setClip: (clip: Clip) => void
  setOffsetMs: (offsetMs: number) => void
  setOutput: (preset: PresetId, tier: Tier) => void
  setRenderJobId: (jobId: string | null) => void
  updateDefaultEffect: (patch: Partial<EffectParams>) => void
}

function revoke(slot: AudioSlot | null) {
  if (slot) URL.revokeObjectURL(slot.objectUrl)
}

export const useEditorStore = create<EditorState>()((set, get) => ({
  audio: null,
  lyrics: null,
  clip: null,
  offsetMs: 0,
  output: DEFAULT_OUTPUT,
  defaultEffect: DEFAULT_EFFECT,
  lineOverrides: {},
  renderJobId: null,

  startAudioUpload: (file) => {
    revoke(get().audio)
    set({
      audio: {
        fileName: file.name,
        objectUrl: URL.createObjectURL(file),
        status: "uploading",
        progress: 0,
        asset: null,
        error: null,
      },
      clip: null,
    })
  },
  setAudioProgress: (progress) =>
    set((s) => (s.audio ? { audio: { ...s.audio, progress } } : s)),
  audioUploaded: (asset) =>
    set((s) =>
      s.audio
        ? {
            audio: { ...s.audio, status: "ready", progress: 1, asset },
            clip: defaultClip(asset.durationMs),
          }
        : s
    ),
  audioFailed: (message) =>
    set((s) => (s.audio ? { audio: { ...s.audio, status: "error", error: message } } : s)),
  clearAudio: () => {
    revoke(get().audio)
    set({ audio: null, clip: null })
  },

  startLyricsUpload: (file) =>
    set({ lyrics: { fileName: file.name, status: "uploading", asset: null, error: null }, lineOverrides: {} }),
  lyricsUploaded: (asset) =>
    set((s) => (s.lyrics ? { lyrics: { ...s.lyrics, status: "ready", asset } } : s)),
  lyricsFailed: (message) =>
    set((s) => (s.lyrics ? { lyrics: { ...s.lyrics, status: "error", error: message } } : s)),
  // Event ids are only meaningful for the lyrics they came from.
  clearLyrics: () => set({ lyrics: null, lineOverrides: {} }),

  setClip: (clip) => set({ clip }),
  setOffsetMs: (offsetMs) => set({ offsetMs }),
  setOutput: (preset, tier) => set({ output: resolveOutput(preset, tier) }),
  setRenderJobId: (renderJobId) => set({ renderJobId }),
  updateDefaultEffect: (patch) => set((s) => ({ defaultEffect: { ...s.defaultEffect, ...patch } })),
}))
