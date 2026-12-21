# ADR Review Manifest

- Status: completed
- Review date: 2026-12-21

## Review Summary

ADR review completed for this change. The user chose design decisions D2 and D8 as durable. D1 (keep `+` and draw it),
D6 (Rune Patch 7) and the rest stay in `design.md` only: D1 keeps the existing text format, and the vendor README
already records Rune patches.

## In-Force ADRs Reviewed

- None. `adr/` did not exist before this change.

## New Durable ADRs Created

- `adr/0001-mirror-the-engine-stress-rule-in-the-app.md` (accepted): the app reads stress marks with a Rust mirror of
  the engine's rule, pinned by shared cases (design D2).
- `adr/0002-acceptance-tests-drive-a-headless-app.md` (accepted): fork acceptance tests drive the real Speak view
  through a headless app driver (design D8).
