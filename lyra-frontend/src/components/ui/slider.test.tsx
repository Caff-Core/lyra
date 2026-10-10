import { render } from "@testing-library/react"
import { describe, expect, it } from "vitest"

import { Slider } from "@/components/ui/slider"

// base-ui's range inputs aren't in jsdom's accessibility tree, so query them directly.
function thumbs(container: HTMLElement) {
  return [...container.querySelectorAll<HTMLInputElement>('input[type="range"]')]
}

describe("Slider", () => {
  it("renders one thumb for a scalar value", () => {
    const { container } = render(<Slider value={5} min={0} max={10} thumbLabels={["Volume"]} />)
    expect(thumbs(container).map((t) => t.getAttribute("aria-label"))).toEqual(["Volume"])
  })

  it("renders one labelled thumb per array value", () => {
    const { container } = render(
      <Slider value={[2, 8]} min={0} max={10} thumbLabels={["Start", "End"]} />
    )
    expect(thumbs(container).map((t) => t.getAttribute("aria-label"))).toEqual(["Start", "End"])
  })
})
