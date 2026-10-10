import { QueryClientProvider } from "@tanstack/react-query"
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router"
import { render, screen } from "@testing-library/react"
import { describe, expect, it } from "vitest"

import { ThemeProvider } from "@/components/theme-provider"
import { queryClient } from "@/lib/query-client"
import { createAppRouter } from "@/router"

function renderAt(path: string) {
  const router = createAppRouter(createMemoryHistory({ initialEntries: [path] }))
  render(
    <QueryClientProvider client={queryClient}>
      <ThemeProvider>
        <RouterProvider router={router} />
      </ThemeProvider>
    </QueryClientProvider>
  )
}

describe("routes", () => {
  it("renders the editor at /", async () => {
    renderAt("/")
    expect(await screen.findByRole("complementary", { name: "Project settings" })).toBeInTheDocument()
    expect(screen.getByText("Video size")).toBeInTheDocument()
    expect(screen.getByRole("button", { name: /play/i })).toBeDisabled()
  })

  it("renders a not-found page for unknown paths", async () => {
    renderAt("/nope")
    expect(await screen.findByText("Page not found.")).toBeInTheDocument()
  })
})
