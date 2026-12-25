# ADR Review Manifest

- Status: completed
- Review date: 2026-12-25

## Review Summary

ADR review completed for this change. The user chose three design decisions as durable: D1 with the settings as used, D3
with D7, and D12. The others stay in `design.md` only, the player's single track (D9) among them. No in-force ADR has to be
revisited: ADR 0006 extends ADR 0002 and does not replace it, and ADR 0003 covers the text of a part because the engine
reads its marks in the same way.

Reviewed again on 2026-12-25 after the Codex review of the plan: the ADRs stay as they are. D1, D3 and D7 carry them out in
more detail. D12 replaces the converters and Normox's model at the same edge as the speech of ADR 0006, because none of them
runs without its model.

## In-Force ADRs Reviewed

- `adr/0002-acceptance-tests-drive-a-headless-app.md` (accepted).
- `adr/0003-mirror-the-engine-stress-rule-and-text-preparation.md` (accepted, supersedes ADR-0001).
- `adr/0001-mirror-the-engine-stress-rule-in-the-app.md` is no longer in force: ADR 0003 supersedes it.

## New Durable ADRs Created

- `adr/0004-the-result-record-says-how-each-part-was-made.md` (accepted): the record holds the settings as used and the
  original text of each part (design D1).
- `adr/0005-the-engine-owns-takes-and-their-licences.md` (accepted): the engine is the only reader and writer of `takes/`
  and decides about licences (design D3, D7).
- `adr/0006-acceptance-tests-run-the-real-engine-rules-on-a-fake-voice.md` (accepted): the fake engine calls the engine's
  own modules and fakes only the speech (design D12).
