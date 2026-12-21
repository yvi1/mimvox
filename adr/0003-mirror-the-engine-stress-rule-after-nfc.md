# 0003. The app reads stress marks with a Rust mirror of the engine's rule, after NFC, pinned by shared cases

- Status: proposed, supersedes ADR-0001
- Date: 2026-12-21
- Supersedes: ADR-0001
- Change: add-click-to-stress

## Context and Problem Statement

ADR 0001 chose a Rust mirror of the engine's stress rule, pinned by shared cases. A review of the plan found two
facts it got wrong:

- The engine does not read marks from the text as typed. `_normalize` in
  `engine/src/mimvox_engine/backends/omnivoice_text.py` first applies Unicode NFC, then reads the marks
  (`take_marks`), and only then spells out numbers. NFC joins some letters with a combining mark into one letter: a
  grave on е or и becomes `ѐ` or `ѝ`, and a breve on у becomes `ў`. None of these is in the engine's vowel set, so
  `м+ѝр` typed with a combining grave gives no stress after NFC. Read without NFC, it would give one.
- ADR 0001 said the engine applies its sentence-start rule after numbers are spelled out, so sentence starts could
  differ from the text box's. Marks are read before numbers are spelled out. Text over 2000 characters is cut into
  pieces only after a sentence end, so every piece starts at a sentence start of the text box's text too.

The problem is still the one ADR 0001 states. The desktop app (Rust) needs the engine's answer to "which vowel of this
word is stressed" while the user types: to draw accents, to find the target vowel of the Stress action and to keep one
main stress per word. The engine may not be running, and drawing runs on every keystroke.

## Considered Options

- A Rust module that mirrors the engine's rule as `_normalize` applies it, NFC included. Rust and Python tests both
  check it against one shared case file.
- The same mirror without NFC, as ADR 0001 described it.
- Asking the engine over IPC.
- Generating Rust tables from the Python code.

## Decision Outcome

Chosen option: "a Rust module that mirrors the engine's rule as `_normalize` applies it, NFC included", because:

- without NFC, the app would draw and act on marks the engine never reads;
- it works with the engine stopped, and is fast enough to run on every keystroke;
- one JSON file is lighter than a generator for a rule of about 60 lines.

`crates/desktop/src/ui/stress.rs` holds pure functions with no UI. It keeps byte offsets into the stored text, so it
does not normalize the whole text. Instead, it composes each letter with the combining marks right after it and
classifies the composed letter, using `unicode-normalization`.

`engine/tests/stress_cases.json` holds the shared cases: a text, a language, and the expected words with their stressed
vowels. A pytest reads the cases as `_normalize` does, through NFC and then `take_marks`. A Rust unit test reads them
with `include_str!` and fails if it finds none. The engine owns the rule; the app follows it.

### Consequences

- Good, because drawing and the Stress action need no engine and no IPC on the typing path.
- Good, because a change to the rule on one side fails a test until both sides and the cases agree. The cases include
  decomposed letters that NFC changes (`м+ѝр`, `+ў`).
- Good, because sentence starts agree between the text box and the engine, so no gap needs to be accepted.
- Bad, because the rule lives in two languages. Any change to the engine's mark rule or to its preparation before
  `take_marks` (a new mark, a new language, a new capital rule, another normalization) must change `stress.rs` and the
  cases in the same pull request.
- Bad, because the desktop crate gains a direct dependency on `unicode-normalization` (MIT or Apache-2.0). It is
  already in `Cargo.lock` through `rmcp` in `crates/mcp`.
- Neutral: `stress.rs` and the case file are upstream code. Only this ADR stays in the fork.
