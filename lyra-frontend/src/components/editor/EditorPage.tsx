import { AudioEngine } from "@/components/editor/AudioEngine"
import { ClipRangeSelector } from "@/components/editor/ClipRangeSelector"
import { ExportDialog } from "@/components/editor/ExportDialog"
import { LyricList } from "@/components/editor/LyricList"
import { OffsetNudge } from "@/components/editor/OffsetNudge"
import { MotionPicker } from "@/components/editor/MotionPicker"
import { OutputPresetPicker } from "@/components/editor/OutputPresetPicker"
import { PreviewCanvas } from "@/components/editor/PreviewCanvas"
import { TransportBar } from "@/components/editor/TransportBar"
import { UploadPanel } from "@/components/editor/UploadPanel"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { useLyrics } from "@/hooks/useLyrics"
import { useTransportShortcuts } from "@/hooks/useTransportShortcuts"
import { useEditorStore } from "@/stores/editorStore"

export function EditorPage() {
  const audio = useEditorStore((s) => s.audio)
  const offsetMs = useEditorStore((s) => s.offsetMs)
  const { events, isLoading } = useLyrics()
  useTransportShortcuts()

  const durationMs = audio?.asset?.durationMs ?? null

  return (
    <div className="grid min-h-0 flex-1 gap-3 p-3 lg:grid-cols-[280px_minmax(0,1fr)_300px] lg:grid-rows-[minmax(0,1fr)_auto]">
      <AudioEngine src={audio?.objectUrl ?? null} events={events} offsetMs={offsetMs} />

      <aside aria-label="Project settings" className="flex flex-col gap-3 lg:row-span-2 lg:overflow-y-auto">
        <UploadPanel />
        <OutputPresetPicker />
        <MotionPicker />
        <OffsetNudge />
      </aside>

      <section aria-label="Preview" className="min-h-64 lg:min-h-0">
        <PreviewCanvas events={events} />
      </section>

      <Card size="sm" className="min-h-64 lg:row-span-2 lg:min-h-0">
        <CardHeader>
          <CardTitle>Lyrics</CardTitle>
        </CardHeader>
        <CardContent className="min-h-0 flex-1 px-0">
          <LyricList events={events} isLoading={isLoading} />
        </CardContent>
      </Card>

      <Card size="sm" className="lg:col-start-2 lg:row-start-2">
        <CardContent className="flex flex-col gap-4">
          <div className="flex items-center gap-3">
            <div className="min-w-0 flex-1">
              <TransportBar durationMs={durationMs} />
            </div>
            <ExportDialog />
          </div>
          {durationMs !== null ? (
            <ClipRangeSelector durationMs={durationMs} />
          ) : (
            <p className="text-xs text-muted-foreground">Upload audio to choose the part of the song to export.</p>
          )}
        </CardContent>
      </Card>
    </div>
  )
}
