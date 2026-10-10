import { createRouter, type RouterHistory } from "@tanstack/react-router"

import { queryClient } from "@/lib/query-client"
import { routeTree } from "@/routeTree.gen"

export function createAppRouter(history?: RouterHistory) {
  return createRouter({
    routeTree,
    history,
    context: { queryClient },
    defaultPreload: "intent",
    scrollRestoration: true,
  })
}

export const router = createAppRouter()

declare module "@tanstack/react-router" {
  interface Register {
    router: typeof router
  }
}
