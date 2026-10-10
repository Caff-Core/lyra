# Known issues and deferred fixes

Living document. Things knowingly left unresolved, with the trigger for fixing them. Remove an entry (and note it in the changelog) when it's fixed.

| ID | Issue | Risk | Fix when | Fix |
|---|---|---|---|---|
| KI-001 | CORS allows all origins (`LYRA_CORS_ORIGINS` defaults to `*`) **with** `allow_credentials=True` in `lyra-backend/app/main.py` | Any site open in the user's browser can call the local API. Low while single-user/local (ADR 0002). | **Before any deployment** or public exposure | Set `LYRA_CORS_ORIGINS` to the frontend origin(s) and drop the default; set `allow_credentials=False` (no auth/cookies in MVP). |

## Changelog

- 2026-10-10 — KI-001 added; fix deferred to deployment at the owner's request.
