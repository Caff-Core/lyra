# 0011 — API conventions: versioned routes, camelCase, error envelope, health

- **Status:** Accepted
- **Date:** 2026-10-10

## Context
The spec asks for consistent error JSON, Pydantic validation and camelCase payloads (its examples use `startMs`, `jobId`). The scaffold already routes under `/api/v1`.

## Decision
- **Routes:** `/api/v1/<resource>`. Routers are built with `app.utils.helpers.create_router(name)`.
- **Casing:** schemas subclass `app.models.base.ApiModel` — snake_case in Python, camelCase on the wire (`alias_generator=to_camel`, `populate_by_name=True`).
- **Errors:** every non-2xx body is

  ```json
  { "error": { "code": "snake_case_code", "message": "Human readable", "details": null } }
  ```

  - Expected failures raise `app.core.errors.AppError(status, code, message, details)`.
  - HTTP errors map to codes from the status phrase (`not_found`, `method_not_allowed`, …).
  - Validation errors → `422 validation_error`, with `details` = `[{loc, msg, type}]`. The submitted input is **never** echoed back.
  - Unhandled exceptions → `500 internal_error` with no details. The stack trace is logged server-side only (no filesystem paths leak, spec §10).
- **Config:** `app.core.config.Settings` (pydantic-settings, `LYRA_` prefix) is read from `lyra/.env`, then `lyra-backend/.env`. Routes receive it via `Depends(get_settings)` so tests can override it.
- **Debug:** `LYRA_DEBUG` defaults to `false`. Only debug mode redirects `/` to `/docs`.
- **Health:** `GET /api/v1/health` always returns 200 with `status: "ok" | "degraded"`, the app version and `{available, version}` for ffmpeg and ffprobe. `degraded` = the API is alive but exports can't run. Binary paths are never included.

## Consequences
- The frontend can parse every error with one zod schema.
- New endpoints must use `ApiModel` and `AppError` rather than raw dicts or `HTTPException` with ad-hoc bodies.
