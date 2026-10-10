# 0006 — Lyrics are read-only; one global offset nudge

- **Status:** Accepted
- **Date:** 2026-10-10

## Context
Spec §15: should users edit lyric text or timestamps in the app? Editing brings mutable events, ID stability problems and re-validation.

## Decision
The LRC is read-only in the MVP. Users fix lyrics in a text editor and re-upload. The project has a single `offsetMs` nudge (positive = lyrics earlier), applied on top of the LRC `[offset:]` tag in both preview and export.

## Consequences
- Event IDs can be deterministic (`evt_{index}`) because events never change after parsing.
- Per-line timing edits are a post-MVP feature and will need a new ADR.
