import { describe, expect, it } from "vitest"

import { DEFAULT_OUTPUT } from "@/lib/presets"
import { buildRenderRequest, type ProjectSnapshot } from "@/lib/project"

const ready: ProjectSnapshot = {
  audioId: "aud_1",
  audioDurationMs: 20_000,
  lyricsId: "lrc_1",
  clip: { startMs: 2000.4, endMs: 4000 },
  offsetMs: -250,
  output: DEFAULT_OUTPUT,
}

describe("buildRenderRequest", () => {
  it("builds the API payload with integer ms", () => {
    expect(buildRenderRequest(ready)).toEqual({
      ok: true,
      request: {
        audioId: "aud_1",
        lyricsId: "lrc_1",
        clip: { startMs: 2000, endMs: 4000 },
        offsetMs: -250,
        output: { preset: "desktop", tier: "1080p", width: 1920, height: 1080, fps: 30 },
      },
    })
  })

  it.each([
    [{ audioId: null }, "no-audio"],
    [{ lyricsId: null }, "no-lyrics"],
    [{ clip: { startMs: 3000, endMs: 3100 } }, "too-short"],
    [{ clip: { startMs: 0, endMs: 25_000 } }, "end-after-duration"],
  ] as const)("blocks %o with %s", (patch, reason) => {
    expect(buildRenderRequest({ ...ready, ...patch })).toEqual({ ok: false, reason })
  })
})
