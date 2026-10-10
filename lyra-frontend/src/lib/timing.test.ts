import { describe, expect, it } from "vitest"

import {
  defaultClip,
  eventDisplayStartMs,
  findActiveEventIndex,
  formatTime,
  MAX_CLIP_MS,
  parseTime,
  validateClip,
  type TimedEvent,
} from "@/lib/timing"

const events: TimedEvent[] = [
  { id: "evt_0", startMs: 1000, endMs: 3000, text: "One" },
  { id: "evt_1", startMs: 3000, endMs: 5000, text: "" },
  { id: "evt_2", startMs: 5000, endMs: 8000, text: "Two" },
]

describe("findActiveEventIndex", () => {
  it.each([
    [0, -1],
    [999, -1],
    [1000, 0],
    [2999, 0],
    [3000, 1],
    [5000, 2],
    [7999, 2],
    [8000, -1],
  ])("at %i ms -> %i", (time, expected) => {
    expect(findActiveEventIndex(events, time)).toBe(expected)
  })

  it("positive offset shows lyrics earlier", () => {
    expect(findActiveEventIndex(events, 500, 500)).toBe(0)
    expect(findActiveEventIndex(events, 7500, 500)).toBe(-1)
  })

  it("negative offset shows lyrics later", () => {
    expect(findActiveEventIndex(events, 1000, -500)).toBe(-1)
    expect(findActiveEventIndex(events, 1500, -500)).toBe(0)
  })

  it("handles empty lists", () => {
    expect(findActiveEventIndex([], 1000)).toBe(-1)
  })

  it("prefers the later of tied events", () => {
    const tied: TimedEvent[] = [
      { id: "a", startMs: 1000, endMs: 1000, text: "A" },
      { id: "b", startMs: 1000, endMs: 2000, text: "B" },
    ]
    expect(findActiveEventIndex(tied, 1000)).toBe(1)
  })
})

describe("eventDisplayStartMs", () => {
  it("applies and clamps the offset", () => {
    expect(eventDisplayStartMs(events[0], 400)).toBe(600)
    expect(eventDisplayStartMs(events[0], -400)).toBe(1400)
    expect(eventDisplayStartMs(events[0], 5000)).toBe(0)
  })
})

describe("validateClip", () => {
  it("accepts a valid clip", () => {
    expect(validateClip({ startMs: 0, endMs: 1000 }, 1000)).toBeNull()
  })
  it.each([
    [{ startMs: -1, endMs: 10 }, "start-negative"],
    [{ startMs: 10, endMs: 10 }, "end-before-start"],
    [{ startMs: 20, endMs: 10 }, "end-before-start"],
    [{ startMs: 0, endMs: 1001 }, "end-after-duration"],
    [{ startMs: 0, endMs: 499 }, "too-short"],
  ])("%o -> %s", (clip, error) => {
    expect(validateClip(clip, 1000)).toBe(error)
  })
  it("rejects clips over the maximum", () => {
    expect(validateClip({ startMs: 0, endMs: MAX_CLIP_MS + 1 }, MAX_CLIP_MS * 2)).toBe("too-long")
  })
})

describe("defaultClip", () => {
  it("covers short songs entirely and caps long ones", () => {
    expect(defaultClip(20_000)).toEqual({ startMs: 0, endMs: 20_000 })
    expect(defaultClip(MAX_CLIP_MS * 2)).toEqual({ startMs: 0, endMs: MAX_CLIP_MS })
  })
})

describe("formatTime / parseTime", () => {
  it.each([
    [0, "0:00.00"],
    [83_456, "1:23.45"],
    [600_000, "10:00.00"],
    [-5, "0:00.00"],
  ])("formats %i as %s", (ms, text) => {
    expect(formatTime(ms)).toBe(text)
  })

  it.each([
    ["1:23.45", 83_450],
    ["1:23", 83_000],
    ["83.5", 83_500],
    [" 0:05.1234 ", 5_123],
    ["90", 90_000],
  ])("parses %s", (text, ms) => {
    expect(parseTime(text)).toBe(ms)
  })

  it.each(["", "abc", "1:75", "1:2:3", "-1"])("rejects %s", (text) => {
    expect(parseTime(text)).toBeNull()
  })

  it("round-trips formatted values", () => {
    expect(parseTime(formatTime(83_450))).toBe(83_450)
  })
})
