import axios, { AxiosError } from "axios"
import { z } from "zod"

import type { EffectParams } from "@/lib/effects"

/** Backend client. Shapes mirror docs/api/README.md; responses are validated with zod. */

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000",
})

const lyricEventSchema = z.object({
  id: z.string(),
  startMs: z.number().int(),
  endMs: z.number().int(),
  text: z.string(),
})

export const audioAssetSchema = z.object({
  id: z.string(),
  filename: z.string(),
  sizeBytes: z.number().int(),
  durationMs: z.number().int(),
  container: z.string(),
  codec: z.string(),
  sampleRate: z.number().int().nullable(),
  channels: z.number().int().nullable(),
  createdAt: z.string(),
})

export const lyricsAssetSchema = z.object({
  id: z.string(),
  filename: z.string(),
  sizeBytes: z.number().int(),
  createdAt: z.string(),
  metadata: z.object({
    title: z.string().nullable(),
    artist: z.string().nullable(),
    album: z.string().nullable(),
    author: z.string().nullable(),
    offsetMs: z.number().int(),
    tags: z.record(z.string(), z.string()),
  }),
  events: z.array(lyricEventSchema),
  warnings: z.array(z.object({ line: z.number().int().nullable(), message: z.string() })),
})

const errorEnvelopeSchema = z.object({
  error: z.object({
    code: z.string(),
    message: z.string(),
    details: z.unknown(),
  }),
})

export const renderJobSchema = z.object({
  jobId: z.string(),
  status: z.enum(["queued", "processing", "completed", "failed", "cancelled"]),
  progress: z.number().int().min(0).max(100),
  downloadUrl: z.string().nullable(),
  error: z.object({ code: z.string(), message: z.string() }).nullable(),
  createdAt: z.string(),
})

export type LyricEvent = z.infer<typeof lyricEventSchema>
export type RenderJob = z.infer<typeof renderJobSchema>
export type RenderStatus = RenderJob["status"]

/** Body of POST /api/v1/renders: the project (docs/glossary). */
export interface RenderRequest {
  audioId: string
  lyricsId: string
  clip: { startMs: number; endMs: number }
  offsetMs: number
  output: { preset: string; tier: string; width: number; height: number; fps: number }
  defaultEffect: EffectParams
  lineOverrides: Record<string, EffectParams>
}
export type AudioAsset = z.infer<typeof audioAssetSchema>
export type LyricsAsset = z.infer<typeof lyricsAssetSchema>

export class ApiError extends Error {
  readonly code: string
  readonly status: number | null
  readonly details: unknown

  constructor(code: string, message: string, status: number | null, details?: unknown) {
    super(message)
    this.name = "ApiError"
    this.code = code
    this.status = status
    this.details = details
  }
}

/** Normalize anything thrown by axios/zod into an ApiError with a readable message. */
export function toApiError(error: unknown): ApiError {
  if (error instanceof ApiError) return error
  if (error instanceof AxiosError) {
    const envelope = errorEnvelopeSchema.safeParse(error.response?.data)
    if (envelope.success) {
      const { code, message, details } = envelope.data.error
      return new ApiError(code, message, error.response?.status ?? null, details)
    }
    if (!error.response) {
      return new ApiError(
        "network_error",
        "Can't reach the Lyra server. Is the backend running?",
        null
      )
    }
    return new ApiError("http_error", `Request failed (${error.response.status})`, error.response.status)
  }
  if (error instanceof z.ZodError) {
    return new ApiError("bad_response", "The server sent an unexpected response.", null)
  }
  return new ApiError("unknown_error", "Something went wrong.", null)
}

async function request<T>(schema: z.ZodType<T>, run: () => Promise<{ data: unknown }>): Promise<T> {
  try {
    const response = await run()
    return schema.parse(response.data)
  } catch (error) {
    throw toApiError(error)
  }
}

function formData(file: File): FormData {
  const data = new FormData()
  data.append("file", file)
  return data
}

export type UploadProgress = (fraction: number) => void

export function uploadAudio(file: File, onProgress?: UploadProgress): Promise<AudioAsset> {
  return request(audioAssetSchema, () =>
    api.post("/api/v1/assets/audio", formData(file), {
      onUploadProgress: (e) => e.total && onProgress?.(e.loaded / e.total),
    })
  )
}

export function uploadLyrics(file: File): Promise<LyricsAsset> {
  return request(lyricsAssetSchema, () => api.post("/api/v1/assets/lyrics", formData(file)))
}

export function getLyrics(lyricsId: string, audioId: string | null): Promise<LyricsAsset> {
  return request(lyricsAssetSchema, () =>
    api.get(`/api/v1/assets/lyrics/${encodeURIComponent(lyricsId)}`, {
      params: audioId ? { audioId } : undefined,
    })
  )
}

export function createRender(body: RenderRequest): Promise<RenderJob> {
  return request(renderJobSchema, () => api.post("/api/v1/renders", body))
}

export function getRender(jobId: string): Promise<RenderJob> {
  return request(renderJobSchema, () => api.get(`/api/v1/renders/${encodeURIComponent(jobId)}`))
}

export async function cancelRender(jobId: string): Promise<void> {
  try {
    await api.delete(`/api/v1/renders/${encodeURIComponent(jobId)}`)
  } catch (error) {
    throw toApiError(error)
  }
}

/** Server-relative paths (e.g. downloadUrl) -> absolute URL on the API origin. */
export function apiUrl(path: string): string {
  return new URL(path, api.defaults.baseURL).toString()
}
