# 0003. The app reads stress marks with a Rust mirror of the engine's rule and text preparation, pinned by shared cases

- Status: accepted, supersedes ADR-0001
- Date: 2026-12-21
- Supersedes: ADR-0001
- Change: add-click-to-stress

## Context and Problem Statement

ADR 0001 chose a Rust mirror of the engine's stress rule, pinned by shared cases. Two reviews of the plan found that
it misdescribed the text the engine reads marks from:

- ADR 0001 said the engine applies its sentence-start rule after numbers are spelled out. In fact marks are read
  before numbers are spelled out.
- The engine does not read marks from the text as typed. Generate trims the outer spaces. Then `normalize` and
  `_normalize` in `engine/src/mimvox_engine/backends/omnivoice_text.py` prepare the text in four steps before
  `take_marks`, in this order:
  - it cuts text over 2000 characters into pieces of whole sentences, each trimmed;
  - it applies Unicode NFC;
  - it removes every private-use sign U+E000 already in the text;
  - it puts U+E000 in place of each OmniVoice phoneme group (`[B EY1 S]`).
- Each of these steps changes what is read:
  - NFC joins some letters with a combining mark into one letter: a grave on е or и becomes `ѐ` or `ѝ`, and a breve on
    у becomes `ў`. None of these is in the engine's vowel set, so `м+ѝр` typed with a combining grave gives no stress.
  - The phoneme sign and the trim change sentence starts, which decide whether a name's inner capital is a stress.
    The engine reads the capital О of `[B EY1 S] МінОборони.` as the stress, because the group counts as one sign.
    It also reads it after 21 leading spaces, because Generate trims them. Read untrimmed, `take_marks` would look
    back only 20 characters and find no sentence start.
  - The order matters too. Written with the Kelvin sign `K`, `[K EY1] МінОборони.` is a phoneme group only after
    NFC turns that sign into `K`. In `2\uE000+угол`, the `+` follows the digit only once the U+E000 is removed, so the
    engine reads no stress there.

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
never rewrites the text. Instead, it follows each step in the engine's order:
1. it leaves out the outer spaces Generate trims;
2. it cuts pieces where `_pieces` cuts them;
3. it applies NFC segment by segment, splitting before each character that NFC never joins with what comes before it,
   using `unicode-normalization`; a code point unassigned in Unicode 16 has combining class 0, so the result equals the
   engine's NFC of the whole text;
4. it skips every U+E000 already in the text;
5. it counts each phoneme group as one sign that is not a letter;
6. it looks back at most 20 characters for a sentence start.

`engine/tests/stress_cases.json` holds the shared cases. Each case has a text as typed (outer spaces included), a
language, the expected words with their stressed vowels, and the text `normalize` gives HolosTTS. A pytest trims each
text as Generate does, cuts it with `_pieces` when it is long, takes each piece through the steps `_normalize` takes
before `take_marks`, and checks the words and stressed vowels `take_marks` returns. It then compares
`normalize(text.strip(), lang, backend="holos")` with the case's HolosTTS text, which pins what the later steps do. A
Rust unit test reads the cases with `include_str!`, passes each text as typed, checks the words and stressed vowels,
and fails if it finds none. The engine owns the rule; the app follows it.

### Consequences

- Good, because drawing and the Stress action need no engine and no IPC on the typing path.
- Good, because a change to the rule on one side fails a test until both sides and the cases agree. The cases include
  decomposed letters that NFC changes (`м+ѝр`, `+ў`), a phoneme group before a name, one written with the Kelvin sign,
  a U+E000 between a digit and a plus, and a name after 21 leading spaces.
- Good, because sentence starts agree between the text box and the engine, so no gap needs to be accepted.
- Bad, because the rule lives in two languages. Any change to the engine's mark rule or to its preparation before
  `take_marks` (a new mark, a new language, a new capital rule, another normalization) must change `stress.rs` and the
  cases in the same pull request.
- Bad, because the app follows `take_marks`, not what reaches the model. Spelling out numbers comes later and can
  lose a stress: `2уг+ол` becomes `дваугол`, and `put_marks` no longer finds `угол`, so no model gets that stress.
  The user chose to keep the `о` of `2угол` a target vowel anyway. The case's HolosTTS text pins today's loss, so a
  separate engine fix shows up as a change to that case.
- Bad, because the desktop crate gains a direct dependency on `unicode-normalization` (MIT or Apache-2.0). It is
  already in `Cargo.lock` through `rmcp` in `crates/mcp`.
- Neutral: `stress.rs` and the case file are upstream code. Only this ADR stays in the fork.
