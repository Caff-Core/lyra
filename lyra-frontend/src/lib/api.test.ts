import { AxiosError, AxiosHeaders } from "axios"
import { describe, expect, it } from "vitest"
import { z } from "zod"

import { ApiError, toApiError } from "@/lib/api"

function axiosError(status: number | null, data?: unknown): AxiosError {
  const config = { headers: new AxiosHeaders() }
  const response =
    status === null
      ? undefined
      : { status, statusText: "", headers: {}, config, data }
  return new AxiosError("failed", "ERR", config, null, response)
}

describe("toApiError", () => {
  it("unwraps the backend error envelope", () => {
    const error = toApiError(
      axiosError(422, { error: { code: "invalid_lrc", message: "Line 2: bad", details: { line: 2 } } })
    )
    expect(error).toBeInstanceOf(ApiError)
    expect(error).toMatchObject({ code: "invalid_lrc", message: "Line 2: bad", status: 422, details: { line: 2 } })
  })

  it("explains network failures", () => {
    expect(toApiError(axiosError(null)).code).toBe("network_error")
  })

  it("falls back for non-envelope HTTP errors", () => {
    expect(toApiError(axiosError(502, "<html>")).message).toBe("Request failed (502)")
  })

  it("flags unexpected response shapes", () => {
    const result = z.object({ id: z.string() }).safeParse({})
    expect(toApiError(result.error).code).toBe("bad_response")
  })
})
