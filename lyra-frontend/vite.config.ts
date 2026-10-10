/// <reference types="vitest/config" />
import { resolve } from "node:path"
import tailwindcss from "@tailwindcss/vite"
import { tanstackRouter } from "@tanstack/router-plugin/vite"
import react from "@vitejs/plugin-react"
import { defineConfig } from "vite"

const sharedDir = resolve(import.meta.dirname, "../shared")

// https://vite.dev/config/
export default defineConfig({
  // One .env at the repo root serves both apps; only VITE_* vars reach the client.
  envDir: resolve(import.meta.dirname, ".."),
  plugins: [
    // Must run before react(): generates src/routeTree.gen.ts from src/routes/.
    tanstackRouter({ target: "react", autoCodeSplitting: true }),
    react(),
    tailwindcss(),
  ],
  resolve: {
    alias: {
      "@": resolve(import.meta.dirname, "./src"),
      // Cross-runtime contracts (presets, golden vectors) shared with the backend.
      "@shared": sharedDir,
    },
  },
  server: {
    fs: {
      allow: [import.meta.dirname, sharedDir],
    },
  },
  test: {
    environment: "jsdom",
    setupFiles: ["./src/test/setup.ts"],
  },
})
