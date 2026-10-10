# shared/

Fixtures consumed by **both** the backend (pytest) and frontend (Vitest) test suites.
Changing a file here changes the contract for both runtimes — update both implementations in the same commit.

Planned contents:

- `golden-vectors.json` — effect inputs and expected outputs at fixed timestamps (see `docs/decisions/0003-preview-export-parity.md`).
- `fixtures/` — synthetic, distributable test media (e.g. 20 s sine-wave WAV and matching LRC).
