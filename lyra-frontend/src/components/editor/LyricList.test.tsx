import { fireEvent, render, screen } from "@testing-library/react"
import { beforeEach, describe, expect, it, vi } from "vitest"

import { LyricList } from "@/components/editor/LyricList"
import { useEditorStore } from "@/stores/editorStore"
import { usePlayerStore } from "@/stores/playerStore"

const events = [
  { id: "evt_0", startMs: 1000, endMs: 3000, text: "First line" },
  { id: "evt_1", startMs: 3000, endMs: 5000, text: "" },
  { id: "evt_2", startMs: 5000, endMs: 8000, text: "Second line" },
]

describe("LyricList", () => {
  beforeEach(() => {
    useEditorStore.setState({ offsetMs: 0, clip: null })
    usePlayerStore.setState({ activeIndex: -1, seek: vi.fn() })
  })

  it("shows an empty state", () => {
    render(<LyricList events={[]} isLoading={false} />)
    expect(screen.getByText(/upload an \.lrc file/i)).toBeInTheDocument()
  })

  it("lists events with timestamps and marks breaks", () => {
    render(<LyricList events={events} isLoading={false} />)
    expect(screen.getByRole("button", { name: /0:01\.00\s*First line/ })).toBeInTheDocument()
    expect(screen.getByText("(break)")).toBeInTheDocument()
  })

  it("marks the active line without relying on color", () => {
    usePlayerStore.setState({ activeIndex: 2 })
    render(<LyricList events={events} isLoading={false} />)
    const active = screen.getByRole("button", { current: true })
    expect(active).toHaveTextContent("Second line")
    expect(active).toHaveTextContent("(now playing)")
  })

  it("seeks to the line's displayed start, including the nudge", () => {
    useEditorStore.setState({ offsetMs: 500 })
    render(<LyricList events={events} isLoading={false} />)
    fireEvent.click(screen.getByRole("button", { name: /Second line/ }))
    expect(usePlayerStore.getState().seek).toHaveBeenCalledWith(4500)
  })

  it("dims lines outside the clip", () => {
    useEditorStore.setState({ clip: { startMs: 4000, endMs: 9000 } })
    render(<LyricList events={events} isLoading={false} />)
    expect(screen.getByRole("button", { name: /First line/ })).toHaveClass("opacity-40")
    expect(screen.getByRole("button", { name: /Second line/ })).not.toHaveClass("opacity-40")
  })
})
