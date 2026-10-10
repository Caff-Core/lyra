# 0008 — Local storage layout and retention

- **Status:** Accepted
- **Date:** 2026-10-10

## Decision
- Root: `LYRA_DATA_DIR` (default `./data`, git-ignored).
- `data/assets/{assetId}/` holds the original file under a server-chosen name, plus `meta.json`. For lyrics, the parsed events are also stored as JSON.
- `data/renders/{jobId}/` holds `job.json`, `progress.json` and `output.mp4`.
- User-supplied filenames are kept only as display metadata and never used in paths or shell arguments.
- Anything older than `LYRA_RETENTION_HOURS` (default 24) is deleted at startup and then every hour.

## Consequences
- The UI must state the retention period (spec §10, privacy).
- Swapping to object storage later only affects the storage service module.
