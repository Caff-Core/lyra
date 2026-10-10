import { QueryClient, QueryClientProvider } from "@tanstack/react-query"
import { fireEvent, render, screen, waitFor } from "@testing-library/react"
import { beforeEach, describe, expect, it, vi } from "vitest"

import { ExportDialog } from "@/components/editor/ExportDialog"
import * as api from "@/lib/api"
import { DEFAULT_EFFECT } from "@/lib/effects"
import { DEFAULT_OUTPUT } from "@/lib/presets"
import { useEditorStore } from "@/stores/editorStore"

vi.mock("@/lib/api", async (importOriginal) => {
  const actual = await importOriginal<typeof api>()
  return { ...actual, createRender: vi.fn(), getRender: vi.fn(), cancelRender: vi.fn() }
})

const job = (patch: Partial<api.RenderJob>): api.RenderJob => ({
  jobId: "job_1",
  status: "queued",
  progress: 0,
  downloadUrl: null,
  error: null,
  createdAt: "2026-10-10T00:00:00Z",
  ...patch,
})

function renderDialog() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  render(
    <QueryClientProvider client={client}>
      <ExportDialog />
    </QueryClientProvider>
  )
}

function readyProject() {
  useEditorStore.setState({
    audio: {
      fileName: "song.mp3",
      objectUrl: "blob:x",
      status: "ready",
      progress: 1,
      error: null,
      asset: {
        id: "aud_1",
        filename: "song.mp3",
        sizeBytes: 1,
        durationMs: 20_000,
        container: "mp3",
        codec: "mp3",
        sampleRate: 44100,
        channels: 2,
        createdAt: "",
      },
    },
    lyrics: {
      fileName: "song.lrc",
      status: "ready",
      error: null,
      asset: {
        id: "lrc_1",
        filename: "song.lrc",
        sizeBytes: 1,
        createdAt: "",
        metadata: { title: null, artist: null, album: null, author: null, offsetMs: 0, tags: {} },
        events: [],
        warnings: [],
      },
    },
    clip: { startMs: 2000, endMs: 4000 },
    offsetMs: 0,
    output: DEFAULT_OUTPUT,
    defaultEffect: DEFAULT_EFFECT,
    lineOverrides: {},
    renderJobId: null,
  })
}

describe("ExportDialog", () => {
  beforeEach(() => {
    vi.mocked(api.createRender).mockReset()
    vi.mocked(api.getRender).mockReset()
  })

  it("is disabled until audio and lyrics are ready", () => {
    useEditorStore.setState({ audio: null, lyrics: null, clip: null, renderJobId: null })
    renderDialog()
    expect(screen.getByRole("button", { name: /export mp4/i })).toBeDisabled()
  })

  it("starts an export with the project payload and offers the download", async () => {
    readyProject()
    vi.mocked(api.createRender).mockResolvedValue(job({ status: "queued" }))
    vi.mocked(api.getRender).mockResolvedValue(
      job({ status: "completed", progress: 100, downloadUrl: "/api/v1/renders/job_1/download" })
    )
    renderDialog()

    fireEvent.click(screen.getByRole("button", { name: /export mp4/i }))
    expect(screen.getByText(/1920×1080/)).toBeInTheDocument()
    expect(screen.getByText(/rights to use/)).toBeInTheDocument()
    fireEvent.click(screen.getByRole("button", { name: /start export/i }))

    await waitFor(() => expect(api.createRender).toHaveBeenCalledTimes(1))
    expect(vi.mocked(api.createRender).mock.calls[0][0]).toEqual({
      audioId: "aud_1",
      lyricsId: "lrc_1",
      clip: { startMs: 2000, endMs: 4000 },
      offsetMs: 0,
      output: { preset: "desktop", tier: "1080p", width: 1920, height: 1080, fps: 30 },
      defaultEffect: { motion: "none", intensity: 0.35, speed: 1, enterMs: 250, exitMs: 250 },
      lineOverrides: {},
    })
    const link = await screen.findByRole("button", { name: /download mp4/i }, { timeout: 3000 })
    expect(link).toHaveAttribute("href", "http://localhost:8000/api/v1/renders/job_1/download")
  })

  it("shows a failed render's message", async () => {
    readyProject()
    useEditorStore.setState({ renderJobId: "job_1" })
    vi.mocked(api.getRender).mockResolvedValue(
      job({ status: "failed", error: { code: "ffmpeg_failed", message: "Video encoding failed." } })
    )
    renderDialog()
    await waitFor(() => expect(api.getRender).toHaveBeenCalled())
    fireEvent.click(screen.getByRole("button", { name: /export mp4/i }))
    expect(await screen.findByRole("alert")).toHaveTextContent("Video encoding failed.")
    expect(screen.getByRole("button", { name: /try again/i })).toBeEnabled()
  })
})
