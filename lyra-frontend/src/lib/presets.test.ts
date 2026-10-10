import { describe, expect, it } from "vitest"

import { DEFAULT_OUTPUT, OUTPUT_PRESETS, resolveOutput, TIERS } from "@/lib/presets"

describe("output presets (ADR 0009)", () => {
  it("defines the four presets", () => {
    expect(OUTPUT_PRESETS.map((p) => p.id)).toEqual(["desktop", "mobile", "square", "portrait"])
  })

  it("dimensions match the declared aspect ratio at every tier", () => {
    for (const preset of OUTPUT_PRESETS) {
      const [aw, ah] = preset.aspect.split(":").map(Number)
      for (const tier of TIERS) {
        const [w, h] = preset.tiers[tier]
        expect(w * ah).toBe(h * aw)
        // H.264 yuv420p needs even dimensions.
        expect(w % 2).toBe(0)
        expect(h % 2).toBe(0)
      }
    }
  })

  it("resolves a preset and tier", () => {
    expect(resolveOutput("mobile", "720p")).toEqual({
      preset: "mobile",
      tier: "720p",
      width: 720,
      height: 1280,
      fps: 30,
    })
  })

  it("defaults to desktop 1080p", () => {
    expect(DEFAULT_OUTPUT).toMatchObject({ preset: "desktop", width: 1920, height: 1080 })
  })
})
