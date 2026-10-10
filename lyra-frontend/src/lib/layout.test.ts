import { describe, expect, it } from "vitest"

import { layoutText, lineX, wrap, type Measurer } from "@/lib/layout"

// Monospace stand-in: every code point is 10 px at 10 px font size, scaling linearly.
function fakeCtx(): Measurer {
  const ctx = {
    font: "10px x",
    measureText(text: string) {
      const px = Number.parseFloat(ctx.font)
      return { width: Array.from(text).length * px }
    },
  }
  return ctx
}

const measure = (s: string) => Array.from(s).length * 10

describe("wrap (contract §3.2)", () => {
  it("wraps greedily by words", () => {
    expect(wrap("aa bb cc dd", measure, 50)).toEqual(["aa bb", "cc dd"])
  })
  it("collapses whitespace", () => {
    expect(wrap("  aa \n  bb ", measure, 100)).toEqual(["aa bb"])
  })
  it("splits words wider than a line by code point", () => {
    expect(wrap("abcdefgh", measure, 30)).toEqual(["abc", "def", "gh"])
    expect(wrap("😀😀😀😀", measure, 20)).toEqual(["😀😀", "😀😀"])
  })
})

describe("layoutText", () => {
  it("uses the scaled font size when it fits", () => {
    const block = layoutText(fakeCtx(), "short", 1920, 1080)
    expect(block).toEqual({ lines: ["short"], fontPx: 68, lineHeight: 85 })
  })
  it("shrinks in 10% steps to fit the height, but not below half size", () => {
    const block = layoutText(fakeCtx(), Array(200).fill("word").join(" "), 640, 360)
    expect(block.fontPx).toBeLessThan(23)
    expect(block.fontPx).toBeGreaterThanOrEqual(Math.floor(23 * 0.5))
  })
})

describe("lineX (contract §3.3)", () => {
  it.each([
    ["left", 80],
    ["center", 400],
    ["right", 720],
  ] as const)("%s", (align, x) => {
    expect(lineX(200, align, 1000)).toBe(x)
  })
})
