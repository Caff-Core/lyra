import { create } from "zustand"

/**
 * Playback state. The <audio> element is the clock (ADR 0003): anything that
 * needs frame accuracy reads `audio.currentTime` directly; `currentTimeMs`
 * here is for UI readouts and updates at the browser's timeupdate rate.
 */

interface PlayerState {
  audio: HTMLAudioElement | null
  isPlaying: boolean
  currentTimeMs: number
  /** Index into the lyric events, or -1. Updated only when it changes. */
  activeIndex: number
  /** When set, playback pauses on reaching this source time (clip preview). */
  stopAtMs: number | null

  attach: (audio: HTMLAudioElement | null) => void
  play: () => void
  pause: () => void
  toggle: () => void
  seek: (ms: number) => void
  playRange: (startMs: number, endMs: number) => void
}

export const usePlayerStore = create<PlayerState>()((set, get) => ({
  audio: null,
  isPlaying: false,
  currentTimeMs: 0,
  activeIndex: -1,
  stopAtMs: null,

  attach: (audio) => set({ audio, isPlaying: false, currentTimeMs: 0, activeIndex: -1, stopAtMs: null }),
  play: () => {
    // play() rejects if the browser blocks it; the UI simply stays paused.
    get().audio?.play().catch(() => set({ isPlaying: false }))
  },
  pause: () => {
    get().audio?.pause()
    set({ stopAtMs: null })
  },
  toggle: () => {
    const { audio, play, pause } = get()
    if (!audio) return
    if (audio.paused) play()
    else pause()
  },
  seek: (ms) => {
    const { audio } = get()
    if (!audio) return
    audio.currentTime = Math.max(0, ms) / 1000
    set({ currentTimeMs: Math.max(0, ms) })
  },
  playRange: (startMs, endMs) => {
    get().seek(startMs)
    set({ stopAtMs: endMs })
    get().play()
  },
}))
