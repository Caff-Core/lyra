# Known issues and deferred fixes

Living document. Things knowingly left unresolved, with the trigger for fixing them. Remove an entry (and note it in the changelog) when it's fixed.

| ID | Issue | Risk | Fix when | Fix |
|---|---|---|---|---|
| KI-001 | CORS allows all origins (`LYRA_CORS_ORIGINS` defaults to `*`) **with** `allow_credentials=True` in `lyra-backend/app/main.py` | Any site open in the user's browser can call the local API. Low while single-user/local (ADR 0002). | **Before any deployment** or public exposure | Set `LYRA_CORS_ORIGINS` to the frontend origin(s) and drop the default; set `allow_credentials=False` (no auth/cookies in MVP). |
| KI-002 | Upload size limits are checked while copying from Starlette's spooled temp file, i.e. **after** the whole multipart body has been received | A huge upload still uses bandwidth and temp disk before it's rejected. Negligible locally. | Before any deployment | Cap the body at the reverse proxy (e.g. nginx `client_max_body_size`) and/or reject on `Content-Length` in middleware. |
| KI-003 | Upload hints and the retention note in the UI hard-code the backend defaults (100 MB, 15 min, 5 min clip, 24 h) | The UI is misleading if `LYRA_*` limits are changed. The server still enforces the real limits. | When limits are changed from their defaults, or before deployment | Expose limits from the backend (e.g. `GET /api/v1/config`) and read them in the UI. |
| KI-004 | The backend reads presets and fonts from `../shared/` relative to `lyra-backend/` | A Docker image built from `lyra-backend/` alone would fail at render time | Step 11 (Dockerfile) | Build from the repo root and copy `shared/` into the image, or make the path configurable (`LYRA_SHARED_DIR`). |

## Changelog

- 2026-10-10 — KI-001 added; fix deferred to deployment at the owner's request.
- 2026-10-10 — KI-002 added (step 5).
- 2026-10-10 — KI-003 added (step 6).
- 2026-10-10 — KI-004 added (step 7).
