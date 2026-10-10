# 0004 — Effect model: motion layer plus fade layer

- **Status:** Accepted — field names and formulas fixed in [contract v1](../animation-contract/v1.md) (ADR 0016)
- **Date:** 2026-10-10

## Context
The spec lists `none`/`fade`/`wave`/`wobble` as effect types, yet its JSON example puts `enterMs`/`exitMs` on a `wave` effect. That implies fade can combine with motion.

## Decision
An effect has two independent layers:
- **motion:** `none` | `wave` | `wobble`, with `intensity` and `speed`.
- **fade:** `enterMs`, `exitMs` (0 disables). Final opacity is `min(entryOpacity, exitOpacity)`.

"Fade only" means motion `none` with a non-zero fade. A project has a `defaultEffect`; `lineOverrides` replace it per event ID.

## Consequences
- The schema differs slightly from the spec's flat `type` field. The exact field names are fixed in the animation contract.
