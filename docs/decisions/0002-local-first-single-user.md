# 0002 — Local-first, single-user MVP

- **Status:** Accepted
- **Date:** 2026-10-10

## Context
Spec §15 left open whether Lyra is local or a public multi-user service. Hosting would bring auth, quotas, rate limiting, abuse handling and a durable queue.

## Decision
The MVP is single-user and self-hosted: no auth, an in-process job manager, local disk storage and limited concurrent renders (default 1). Boundaries stay hosting-ready: opaque server-generated asset IDs, sandboxed paths, `subprocess` argument arrays only, configurable CORS origins and limits.

## Alternatives considered
- **Hosted multi-user now:** much larger scope, little value for the first version.
- **Local now plus rate limits and Docker:** deferred; Docker is still planned for step 11.

## Consequences
- Job state is in memory and lost on restart (acceptable).
- Moving to hosting later means swapping storage, the queue and adding auth, not rewriting the core.
