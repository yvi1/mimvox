# 0001. The app reads stress marks with a Rust mirror of the engine's rule, pinned by shared cases

- Status: accepted
- Date: 2026-12-21
- Change: add-click-to-stress

## Context and Problem Statement

The engine (Python, `engine/src/mimvox_engine/backends/omnivoice_stress.py`) decides which vowel of a word is
stressed. A `+` before a vowel and an acute after it count. A capital vowel counts too, with rules for names in
mid-sentence, sentence starts and all-caps words.

The desktop app (Rust) now needs the same answer while the user types: to draw accents, to find the target vowel of
the Stress action and to keep one main stress per word. If the two disagree, the app shows one stress and the model
speaks another. The engine may not be running while the user edits, and drawing runs on every keystroke.

## Considered Options

- A Rust module that mirrors the engine's rule. Rust and Python tests both check it against one shared case file.
- Asking the engine over IPC.
- Generating Rust tables from the Python code.

## Decision Outcome

Chosen option: "a Rust module that mirrors the engine's rule", because:

- it works with the engine stopped;
- it is fast enough to run on every keystroke;
- one JSON file is lighter than a generator for a rule of about 60 lines.

`crates/desktop/src/ui/stress.rs` holds pure functions with no UI. `engine/tests/stress_cases.json` holds the shared
cases: a text, a language, and the expected words with their stressed vowels. A pytest reads the cases through
`take_marks`, and a Rust unit test reads them with `include_str!`. The engine owns the rule; the app follows it.

### Consequences

- Good, because drawing and the Stress action need no engine and no IPC on the typing path.
- Good, because a change to the rule on one side fails a test until both sides and the cases agree.
- Bad, because the rule lives in two languages. Any change to the engine's mark rule (a new mark, a new language, a
  new capital rule) must change `stress.rs` and the cases in the same pull request.
- Bad, because the engine applies its sentence-start rule to prepared text, after numbers are spelled out and long
  text is cut into pieces. In rare cases its sentence start differs from the text box's. This gap is accepted.
- Neutral: `stress.rs` and the case file are upstream code. Only this ADR stays in the fork.
