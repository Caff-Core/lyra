import type { QueryClient } from "@tanstack/react-query"
import { createRootRouteWithContext, Link, Outlet } from "@tanstack/react-router"
import { lazy, Suspense } from "react"

import { AppHeader } from "@/components/AppHeader"
import { Toaster } from "@/components/ui/sonner"
import { TooltipProvider } from "@/components/ui/tooltip"

export interface RouterContext {
  queryClient: QueryClient
}

const RouterDevtools = import.meta.env.DEV
  ? lazy(() =>
      import("@tanstack/react-router-devtools").then((m) => ({ default: m.TanStackRouterDevtools }))
    )
  : () => null

export const Route = createRootRouteWithContext<RouterContext>()({
  component: RootLayout,
  notFoundComponent: NotFound,
})

function RootLayout() {
  return (
    <TooltipProvider>
      <div className="flex h-svh flex-col">
        <AppHeader />
        <main className="flex min-h-0 flex-1 flex-col overflow-y-auto lg:overflow-hidden">
          <Outlet />
        </main>
      </div>
      <Toaster />
      <Suspense>
        <RouterDevtools position="bottom-right" />
      </Suspense>
    </TooltipProvider>
  )
}

function NotFound() {
  return (
    <div className="flex flex-1 flex-col items-center justify-center gap-2 text-sm">
      <p>Page not found.</p>
      <Link to="/" className="text-primary underline-offset-4 hover:underline">
        Back to the editor
      </Link>
    </div>
  )
}
