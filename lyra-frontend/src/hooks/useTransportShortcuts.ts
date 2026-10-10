import { useEffect } from "react"

import { usePlayerStore } from "@/stores/playerStore"

const SEEK_STEP_MS = 5000
// Let focused controls handle their own keys (Space on a button, arrows on a slider).
const INTERACTIVE = "input, textarea, select, button, [role='slider'], [role='option'], [contenteditable='true']"

/** Space: play/pause. ←/→: seek 5 s. Ignored while a control has focus. */
export function useTransportShortcuts() {
  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.metaKey || event.ctrlKey || event.altKey) return
      if (event.target instanceof Element && event.target.closest(INTERACTIVE)) return
      const player = usePlayerStore.getState()
      if (!player.audio) return
      if (event.code === "Space") {
        event.preventDefault()
        player.toggle()
      } else if (event.key === "ArrowLeft") {
        event.preventDefault()
        player.seek(player.currentTimeMs - SEEK_STEP_MS)
      } else if (event.key === "ArrowRight") {
        event.preventDefault()
        player.seek(player.currentTimeMs + SEEK_STEP_MS)
      }
    }
    window.addEventListener("keydown", onKeyDown)
    return () => window.removeEventListener("keydown", onKeyDown)
  }, [])
}
