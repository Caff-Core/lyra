import { useEffect, useRef } from "react"

import type { LyricEvent } from "@/lib/api"
import { findActiveEventIndex } from "@/lib/timing"
import { usePlayerStore } from "@/stores/playerStore"

interface AudioEngineProps {
  src: string | null
  events: readonly LyricEvent[]
  offsetMs: number
}

/**
 * Owns the <audio> element. While playing, a rAF loop reads the media clock
 * and publishes the active lyric index (only when it changes) and enforces
 * clip-preview stop points. No React state changes per frame.
 */
export function AudioEngine({ src, events, offsetMs }: AudioEngineProps) {
  const audioRef = useRef<HTMLAudioElement>(null)
  // Latest values for the rAF loop without restarting it.
  const latest = useRef({ events, offsetMs })
  useEffect(() => {
    latest.current = { events, offsetMs }
  }, [events, offsetMs])

  useEffect(() => {
    const audio = audioRef.current
    usePlayerStore.getState().attach(audio)
    if (!audio) return

    let frame = 0
    const tick = () => {
      const state = usePlayerStore.getState()
      const nowMs = audio.currentTime * 1000
      if (state.stopAtMs !== null && nowMs >= state.stopAtMs) {
        state.pause()
        state.seek(state.stopAtMs)
      }
      publishActive(nowMs)
      if (!audio.paused) frame = requestAnimationFrame(tick)
    }
    const publishActive = (nowMs: number) => {
      const index = findActiveEventIndex(latest.current.events, nowMs, latest.current.offsetMs)
      if (index !== usePlayerStore.getState().activeIndex) {
        usePlayerStore.setState({ activeIndex: index })
      }
    }

    const onPlay = () => {
      usePlayerStore.setState({ isPlaying: true })
      cancelAnimationFrame(frame)
      frame = requestAnimationFrame(tick)
    }
    const onPause = () => {
      usePlayerStore.setState({ isPlaying: false })
      cancelAnimationFrame(frame)
    }
    const onTime = () => {
      const nowMs = audio.currentTime * 1000
      usePlayerStore.setState({ currentTimeMs: nowMs })
      // Keeps the highlight right after seeks while paused.
      publishActive(nowMs)
    }

    audio.addEventListener("play", onPlay)
    audio.addEventListener("pause", onPause)
    audio.addEventListener("ended", onPause)
    audio.addEventListener("timeupdate", onTime)
    audio.addEventListener("seeked", onTime)
    return () => {
      cancelAnimationFrame(frame)
      audio.removeEventListener("play", onPlay)
      audio.removeEventListener("pause", onPause)
      audio.removeEventListener("ended", onPause)
      audio.removeEventListener("timeupdate", onTime)
      audio.removeEventListener("seeked", onTime)
      usePlayerStore.getState().attach(null)
    }
  }, [src])

  // Re-evaluate the highlight when lyrics or the offset change while paused.
  useEffect(() => {
    const audio = audioRef.current
    if (!audio) return
    const index = findActiveEventIndex(events, audio.currentTime * 1000, offsetMs)
    usePlayerStore.setState({ activeIndex: index })
  }, [events, offsetMs])

  if (!src) return null
  return <audio ref={audioRef} src={src} preload="auto" className="hidden" />
}
