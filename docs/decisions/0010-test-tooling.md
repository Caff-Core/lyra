# 0010 — Test tooling

- **Status:** Accepted (amends 0007)
- **Date:** 2026-10-10

## Context
ADR 0007 listed `httpx` as the backend test-client dependency. Current Starlette emits `StarletteDeprecationWarning: Using httpx with starlette.testclient is deprecated; install httpx2 instead.` The frontend also needs a DOM environment for component tests.

## Decision
**Backend**
- Dev dependencies: `pytest`, `httpx2` (replaces `httpx`).
- Tests live in `lyra-backend/tests/`; `testpaths` is set in `pyproject.toml`.

**Frontend**
- Dev dependencies: `vitest`, `@testing-library/react`, `@testing-library/jest-dom`, `jsdom`.
- Vitest is configured in `vite.config.ts` (`test` key, `jsdom` environment) so it reuses the `@/` alias. Setup file: `src/test/setup.ts`.
- Scripts: `bun run test` (single run) and `bun run test:watch`.
- Test files sit next to the code they cover (`*.test.ts(x)`).

## Consequences
- One Vite config serves both dev and test. A separate `vitest.config.ts` is only needed if they diverge.
