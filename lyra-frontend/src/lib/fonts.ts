import fontUrl from "@shared/fonts/inter/Inter-SemiBold.ttf?url"

import { FONT_FAMILY } from "@/lib/layout"

let loading: Promise<void> | null = null

async function load(): Promise<void> {
  if (typeof FontFace === "undefined") return // e.g. jsdom
  const face = await new FontFace(FONT_FAMILY, `url(${fontUrl})`).load()
  document.fonts.add(face)
}

/** Registers the same TTF the exporter uses (contract §3.1). Resolves once usable. */
export function loadLyricFont(): Promise<void> {
  loading ??= load()
  return loading
}
