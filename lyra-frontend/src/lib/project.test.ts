import { describe, expect, it } from "vitest"

import { DEFAULT_EFFECT } from "@/lib/effects"
import { DEFAULT_OUTPUT } from "@/lib/presets"
import { buildRenderRequest, type ProjectSnapshot } from "@/lib/project"

const ready: ProjectSnapshot = {
  audioId: "aud_1",
  audioDurationMs: 20_000,
  lyricsId: "lrc_1",
  clip: { startMs: 2000.4, endMs: 4000 },
  offsetMs: -250,
  output: DEFAULT_OUTPUT,
  defaultEffect: { ...DEFAULT_EFFECT, motion: "wave" },
  lineOverrides: { evt_2: { ...DEFAULT_EFFECT, motion: "wobble" } },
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
        defaultEffect: { motion: "wave", intensity: 0.35, speed: 1, enterMs: 250, exitMs: 250 },
        lineOverrides: { evt_2: { motion: "wobble", intensity: 0.35, speed: 1, enterMs: 250, exitMs: 250 } },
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
