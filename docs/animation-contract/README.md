# Animation contract

The single specification that the browser preview (TypeScript, Canvas 2D) and the exporter (Python, Pillow) both implement (ADR 0003).

| Version | Status | Document |
|---|---|---|
| **v1** | **Current** | [`v1.md`](v1.md) |

## Versioning rules

- A change that alters output for any existing input (formula, constant, rounding, layout rule) → **new version** (`v2.md`). Bump `CONTRACT_VERSION` in `shared/tools/golden_vectors.py`, `lyra-backend/app/services/contract.py` and `lyra-frontend/src/lib/goldenVectors.test.ts`; regenerate the vectors; update both runtimes in the same commit. Mark the old file "Superseded by vN".
- A purely additive change (a new optional parameter whose default reproduces previous output exactly) may be appended to the current version with a changelog entry and new vectors.
- Typos and clarifications that don't change meaning may be edited in place.
