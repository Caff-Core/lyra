# 0001 — Single monorepo

- **Status:** Accepted
- **Date:** 2026-10-10

## Context
Backend and frontend started as two separate git repos, each with a single commit. The animation contract and golden-vector fixtures must be shared by both, and `docs/` sat outside both repos, unversioned.

## Decision
One git repo at `lyra/` containing `lyra-backend/`, `lyra-frontend/`, `shared/` and `docs/`. Both test suites read `shared/` by relative path.

The original single-commit histories were not imported. The nested `.git` directories were moved to `../.lyra-git-backup-2026-10-10/` and can be deleted once no longer needed.

## Alternatives considered
- **Two repos plus a sync script or submodule:** extra friction and a high risk of the contract drifting between the runtimes.

## Consequences
- Contract changes and both implementations land in one atomic commit.
- CI must run both stacks (uv and bun).
