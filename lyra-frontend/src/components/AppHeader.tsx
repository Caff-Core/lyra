import { Link } from "@tanstack/react-router"
import { MoonIcon, SunIcon } from "lucide-react"

import { useTheme } from "@/components/theme-provider"
import { Button } from "@/components/ui/button"

export function AppHeader() {
  const { theme, setTheme } = useTheme()
  const isDark =
    theme === "dark" || (theme === "system" && window.matchMedia("(prefers-color-scheme: dark)").matches)

  return (
    <header className="flex h-12 shrink-0 items-center gap-4 border-b px-4">
      <Link to="/" className="text-sm font-semibold tracking-tight">
        Lyra
      </Link>
      <nav aria-label="Main" className="flex items-center gap-3 text-xs">
        <Link to="/" className="text-muted-foreground data-[status=active]:text-foreground">
          Editor
        </Link>
      </nav>
      <Button
        variant="ghost"
        size="icon-sm"
        className="ml-auto"
        aria-label={isDark ? "Switch to light theme (D)" : "Switch to dark theme (D)"}
        onClick={() => setTheme(isDark ? "light" : "dark")}
      >
        {isDark ? <SunIcon /> : <MoonIcon />}
      </Button>
    </header>
  )
}
