import { keepPreviousData, useQuery } from "@tanstack/react-query"

import { getLyrics, type LyricEvent } from "@/lib/api"
import { useEditorStore } from "@/stores/editorStore"

const EMPTY: LyricEvent[] = []

/**
 * Lyric events for the current project. Once the audio is uploaded, the
 * lyrics are re-fetched with its id so the final event ends at the audio end.
 */
export function useLyrics() {
  const lyricsId = useEditorStore((s) => (s.lyrics?.status === "ready" ? s.lyrics.asset!.id : null))
  const audioId = useEditorStore((s) => (s.audio?.status === "ready" ? s.audio.asset!.id : null))

  const query = useQuery({
    queryKey: ["lyrics", lyricsId, audioId],
    queryFn: () => getLyrics(lyricsId!, audioId),
    enabled: lyricsId !== null,
    placeholderData: keepPreviousData,
    staleTime: Infinity,
  })

  // keepPreviousData would otherwise keep showing lyrics after they are removed.
  return { ...query, events: lyricsId === null ? EMPTY : (query.data?.events ?? EMPTY) }
}
