import { AlertCircleIcon, FileMusicIcon, FileTextIcon, Loader2Icon, XIcon } from "lucide-react"

import { FileDrop } from "@/components/editor/FileDrop"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Progress } from "@/components/ui/progress"
import { useAudioUpload, useLyricsUpload } from "@/hooks/useUploads"
import { formatTime } from "@/lib/timing"
import { useEditorStore, type UploadStatus } from "@/stores/editorStore"

const RETENTION_NOTE = "Files stay on your Lyra server and are deleted after 24 hours."

export function UploadPanel() {
  const audio = useEditorStore((s) => s.audio)
  const lyrics = useEditorStore((s) => s.lyrics)
  const clearAudio = useEditorStore((s) => s.clearAudio)
  const clearLyrics = useEditorStore((s) => s.clearLyrics)
  const audioUpload = useAudioUpload()
  const lyricsUpload = useLyricsUpload()

  return (
    <Card size="sm">
      <CardHeader>
        <CardTitle>Files</CardTitle>
        <CardDescription>{RETENTION_NOTE}</CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-3">
        {audio ? (
          <AssetRow
            icon={<FileMusicIcon className="size-4" />}
            name={audio.fileName}
            status={audio.status}
            detail={audio.asset ? formatTime(audio.asset.durationMs) : null}
            error={audio.error}
            progress={audio.status === "uploading" ? audio.progress : null}
            onRemove={clearAudio}
            removeLabel="Remove audio"
          />
        ) : (
          <FileDrop
            label="Audio"
            hint="MP3, WAV or M4A · up to 100 MB · 15 min"
            accept=".mp3,.wav,.m4a,audio/mpeg,audio/wav,audio/mp4"
            icon={<FileMusicIcon className="size-5" />}
            onFile={(file) => audioUpload.mutate(file)}
          />
        )}

        {lyrics ? (
          <AssetRow
            icon={<FileTextIcon className="size-4" />}
            name={lyrics.fileName}
            status={lyrics.status}
            detail={lyrics.asset ? `${lyrics.asset.events.filter((e) => e.text).length} lines` : null}
            error={lyrics.error}
            progress={null}
            onRemove={clearLyrics}
            removeLabel="Remove lyrics"
            warnings={lyrics.asset?.warnings.map((w) => (w.line ? `Line ${w.line}: ${w.message}` : w.message))}
          />
        ) : (
          <FileDrop
            label="Lyrics"
            hint="Timestamped .lrc file"
            accept=".lrc"
            icon={<FileTextIcon className="size-5" />}
            onFile={(file) => lyricsUpload.mutate(file)}
          />
        )}
      </CardContent>
    </Card>
  )
}

interface AssetRowProps {
  icon: React.ReactNode
  name: string
  status: UploadStatus
  detail: string | null
  error: string | null
  progress: number | null
  warnings?: string[]
  onRemove: () => void
  removeLabel: string
}

function AssetRow({ icon, name, status, detail, error, progress, warnings, onRemove, removeLabel }: AssetRowProps) {
  return (
    <div className="flex flex-col gap-2 rounded-lg border p-3 text-xs">
      <div className="flex items-center gap-2">
        <span className="text-muted-foreground" aria-hidden>
          {icon}
        </span>
        <span className="min-w-0 flex-1 truncate font-medium" title={name}>
          {name}
        </span>
        {status === "uploading" && <Loader2Icon className="size-3.5 animate-spin" aria-label="Uploading" />}
        {detail && <span className="text-muted-foreground tabular-nums">{detail}</span>}
        <Button variant="ghost" size="icon-xs" onClick={onRemove} aria-label={removeLabel}>
          <XIcon />
        </Button>
      </div>
      {progress !== null && <Progress value={Math.round(progress * 100)} aria-label="Upload progress" />}
      {error && (
        <p role="alert" className="flex items-start gap-1.5 text-destructive">
          <AlertCircleIcon className="mt-0.5 size-3.5 shrink-0" aria-hidden />
          {error}
        </p>
      )}
      {warnings && warnings.length > 0 && (
        <details className="text-muted-foreground">
          <summary className="cursor-pointer">
            {warnings.length} warning{warnings.length > 1 ? "s" : ""}
          </summary>
          <ul className="mt-1 list-disc pl-4">
            {warnings.map((w, i) => (
              <li key={i}>{w}</li>
            ))}
          </ul>
        </details>
      )}
    </div>
  )
}
