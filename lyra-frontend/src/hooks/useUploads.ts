import { useMutation, useQueryClient } from "@tanstack/react-query"

import { uploadAudio, uploadLyrics } from "@/lib/api"
import { useEditorStore } from "@/stores/editorStore"

export function useAudioUpload() {
  const { startAudioUpload, setAudioProgress, audioUploaded, audioFailed } = useEditorStore.getState()
  return useMutation({
    mutationFn: (file: File) => {
      startAudioUpload(file)
      return uploadAudio(file, setAudioProgress)
    },
    onSuccess: audioUploaded,
    onError: (error) => audioFailed(error.message),
  })
}

export function useLyricsUpload() {
  const queryClient = useQueryClient()
  const { startLyricsUpload, lyricsUploaded, lyricsFailed } = useEditorStore.getState()
  return useMutation({
    mutationFn: (file: File) => {
      startLyricsUpload(file)
      return uploadLyrics(file)
    },
    onSuccess: (asset) => {
      // Prime the no-audio cache entry so the list renders without a refetch.
      queryClient.setQueryData(["lyrics", asset.id, null], asset)
      lyricsUploaded(asset)
    },
    onError: (error) => lyricsFailed(error.message),
  })
}
