# ADR Review Manifest

- Status: completed
- Review date: 2026-12-21

## Review Summary

ADR review completed for this change. The user chose design decisions D2 and D8 as durable. D1 (keep `+` and draw it),
D6 (Rune Patch 7) and the rest stay in `design.md` only: D1 keeps the existing text format, and the vendor README
already records Rune patches. A review of the plan found that ADR 0001 misstated how the engine prepares text before
reading marks. ADR 0003 supersedes it; ADR 0001 stays unchanged as a record. The user accepted ADR 0003 on
2026-12-22.

The owner's answer on issue #488 (2026-12-22) revised the plan: the Stress action writes a real U+0301 and nothing
is drawn from a `+`. ADR 0002 and ADR 0003 stay in force: the app still reads marks as the engine does, to find and
move a word's stress, though ADR 0003's "to draw accents" no longer applies. No ADR was added.

## In-Force ADRs Reviewed

- `adr/0002-acceptance-tests-drive-a-headless-app.md` (accepted).
- `adr/0003-mirror-the-engine-stress-rule-and-text-preparation.md` (accepted, supersedes ADR-0001).
- `adr/0001-mirror-the-engine-stress-rule-in-the-app.md` is no longer in force: ADR 0003 supersedes it.

## New Durable ADRs Created

- `adr/0001-mirror-the-engine-stress-rule-in-the-app.md` (accepted): the app reads stress marks with a Rust mirror of
  the engine's rule, pinned by shared cases (design D2).
- `adr/0002-acceptance-tests-drive-a-headless-app.md` (accepted): fork acceptance tests drive the real Speak view
  through a headless app driver (design D8).
- `adr/0003-mirror-the-engine-stress-rule-and-text-preparation.md` (accepted, supersedes ADR-0001): the same
  mirror, reading marks in the text as the engine prepares it before `take_marks` (design D2).
