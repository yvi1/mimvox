# 0003. The app reads stress marks with a Rust mirror of the engine's rule and text preparation, pinned by shared cases

- Status: proposed, supersedes ADR-0001
- Date: 2026-12-21
- Supersedes: ADR-0001
- Change: add-click-to-stress

## Context and Problem Statement

ADR 0001 chose a Rust mirror of the engine's stress rule, pinned by shared cases. Two reviews of the plan found that
it misdescribed the text the engine reads marks from:

- ADR 0001 said the engine applies its sentence-start rule after numbers are spelled out. In fact marks are read
  before numbers are spelled out.
- The engine does not read marks from the text as typed. Generate trims the outer spaces. Then `_normalize` in
  `engine/src/mimvox_engine/backends/omnivoice_text.py` prepares the text in three steps before `take_marks`:
  - it cuts text over 2000 characters into pieces of whole sentences, each trimmed;
  - it applies Unicode NFC;
  - it puts one private-use sign in place of each OmniVoice phoneme group (`[B EY1 S]`).
- Each of these steps changes what is read:
  - NFC joins some letters with a combining mark into one letter: a grave on е or и becomes `ѐ` or `ѝ`, and a breve on
    у becomes `ў`. None of these is in the engine's vowel set, so `м+ѝр` typed with a combining grave gives no stress.
  - The phoneme sign and the trim change sentence starts, which decide whether a name's inner capital is a stress.
    The engine reads the capital О of `[B EY1 S] МінОборони.` as the stress, because the group counts as one sign.
    It also reads it after 21 leading spaces, because Generate trims them. Read untrimmed, `take_marks` would look
    back only 20 characters and find no sentence start.

The problem is still the one ADR 0001 states. The desktop app (Rust) needs the engine's answer to "which vowel of this
word is stressed" while the user types: to draw accents, to find the target vowel of the Stress action and to keep one
main stress per word. The engine may not be running, and drawing runs on every keystroke.

## Considered Options

- A Rust module that mirrors the engine's rule together with every preparation step before `take_marks`. Rust and
  Python tests both check it against one shared case file.
- The same mirror on the text as typed, as ADR 0001 described it.
- Leaving the preparation out and accepting the differences.
- Asking the engine over IPC.
- Generating Rust tables from the Python code.

## Decision Outcome

Chosen option: "a Rust module that mirrors the engine's rule together with every preparation step before
`take_marks`", because:

- without the preparation, the app would draw and act on marks the engine never reads, and would treat a name's
  capital differently from the engine;
- it works with the engine stopped, and is fast enough to run on every keystroke;
- one JSON file is lighter than a generator for a rule of about 60 lines.

`crates/desktop/src/ui/stress.rs` holds pure functions with no UI. It keeps byte offsets into the stored text, so it
never rewrites the text. Instead, it follows each step:
- it leaves out the outer spaces Generate trims;
- it cuts pieces where `_pieces` cuts them;
- it counts each phoneme group as one sign that is not a letter;
- it composes each letter with the combining marks right after it, using `unicode-normalization`;
- it looks back at most 20 characters for a sentence start.

`engine/tests/stress_cases.json` holds the shared cases: a text, a language, and the expected words with their stressed
vowels. A pytest reads the cases through the same steps `_normalize` takes before `take_marks`. It also checks each case
against `normalize(..., backend="holos")`, which writes every stress as an acute, so a later change to those steps
fails the test. A Rust unit test reads the cases with `include_str!` and fails if it finds none. The engine owns the
rule; the app follows it.

### Consequences

- Good, because drawing and the Stress action need no engine and no IPC on the typing path.
- Good, because a change to the rule on one side fails a test until both sides and the cases agree. The cases include
  decomposed letters that NFC changes (`м+ѝр`, `+ў`), a phoneme group before a name, and a name after more than 20
  leading spaces.
- Good, because sentence starts agree between the text box and the engine, so no gap needs to be accepted.
- Bad, because the rule lives in two languages. Any change to the engine's mark rule or to its preparation before
  `take_marks` (a new mark, a new language, a new capital rule, another normalization) must change `stress.rs` and the
  cases in the same pull request.
- Bad, because the desktop crate gains a direct dependency on `unicode-normalization` (MIT or Apache-2.0). It is
  already in `Cargo.lock` through `rmcp` in `crates/mcp`.
- Neutral: `stress.rs` and the case file are upstream code. Only this ADR stays in the fork.
