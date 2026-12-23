## Context

Speak's text box is the app's `TextArea` component (`crates/desktop/src/ui/components.rs`) around Rune's `text_input`,
holding `s.speak.text`, a Rune `TextEdit`. Its head (`text_panel` in `crates/desktop/src/ui/speak.rs`) has Undo, Redo,
Clear, Open, the **Marks** button and the Text/Book switch. `language_row` shows the **stress hint** for Ukrainian
(`speak.stress_hint` with `співак+ом`, or `speak.stress_exact` with Exact Ukrainian stress) and Russian (`м+ука`), in
Text and in Book. The guide under **Marks** (`crates/desktop/src/ui/marks.rs`) opens only from Text mode.

The engine reads **stress marks** in `uk`, `ru` and `be` in `take_marks` and `_read`
(`engine/src/mimvox_engine/backends/omnivoice_stress.py`), after dropping graves. `_normalize`
(`backends/omnivoice_text.py`) first applies Unicode NFC and removes any U+E000 already in the text, then puts that
private-use sign in place of each OmniVoice phoneme group (`[B EY1 S]`), then reads the marks, then spells out
numbers, and finally hands each model the marks in its own form: a capital vowel, or U+0301 for Chatterbox, HolosTTS
and Russian ZONOS3-Mini.
Text over 2000 characters is first cut into pieces of whole sentences, each trimmed. Generate sends the **stored text**
with its outer spaces trimmed, and nothing in the app reads marks today.

What the vendored Rune (`crates/desktop/vendor/rune-patched`, rev `2c23e0a`) and its `rune-edit` crate already give:

- Off macOS, a window turns a command chord on a key that types a non-ASCII letter into the US character of that
  physical key (`remap_non_ascii_command` in `window/keys.rs`): Ctrl+Э and Ctrl+Є arrive as `Key::Command('\'')`. On
  macOS the remap is off, so ⌘+Э arrives as `Key::Command('э')`. Key handlers also see where the key sits:
  `Tx::physical_key()`. Headless runs supply it with `Runtime::key_with`. A key can also arrive with no logical event
  at all: on Windows' US-International layout, Ctrl+' is a dead key. `El::on_physical_input` on the focused element
  sees every physical press first (`PhysicalInput::Key`), and returning `true` stops the logical routing. Headless runs
  send such a press with `Runtime::physical_input`. Rune's editor binds only z, y, a, b, i, u, c and x, and the app
  binds Ctrl/Cmd+Enter, so the apostrophe key is free.
- `TextEdit::undo_group` makes several edits one undo step (`replace_text` uses it). `TextEdit::is_composing()` tells
  when an input method is composing.
- The app's own UI tests run the whole view headless with `rune::runtime::Runtime::with_text` and the bundled Noto
  fonts, without a GPU (`licence.rs` tests). `Runtime::use_clipboard` gives a run its own clipboard in memory.
- The app writes `speak-text.txt` and its settings into the data folder (`MIMVOX_DATA`, else the user's own). It does
  so from `speak::settle`, in a background thread, unless the run is scripted (`--snap`, `--script` and the like) or a
  `cfg(test)` build.

The decisions come from the user's grill-me answers, the council round (`proposal.council.md`), an independent review
of the plan and the owner's answer on https://github.com/tarpetos/mimvox/issues/488 (2026-12-22): a real accent goes
into the text instead of a `+` drawn as one, Rune stays unpatched, and Ctrl+click is left out for now. Specs:
`specs/stress-marks`, `specs/stress-placement`, `specs/stress-hint`. ADR 0003 (which supersedes ADR 0001) and ADR 0002
constrain this design.

## Goals / Non-Goals

**Goals:**

- Add the **Stress action** through the **stress button** and the **stress shortcut**: a real **stress accent** (U+0301)
  in the **stored text**, one **main stress** per **word**, one undo step, the caret and selection kept.
- Read marks in the app exactly as the engine does, and pin it with the **shared stress cases**.
- Add the **action line**, the Belarusian **stress hint** and the guide's shortcut line, in 16 locales.
- Executable acceptance tests for all three specs, kept in the fork.

**Non-Goals:**

- Drawing a typed `+` as an accent. It stays as typed.
- A Ctrl/Cmd+click gesture, and announcing the result of a **Stress action** to screen readers. The owner left both out
  for now.
- Any change to the engine's behaviour, to Rune, to the API or MCP, to Book, or to Edit's line editors.
- Automatic stress placement.

## Decisions

### Diagrams

Container view (what runs, and what the acceptance tests drive):

```mermaid
flowchart LR
  user[User]
  app["Mimvox desktop app<br/>Rust, Rune UI"]
  engine["Engine<br/>Python process"]
  models["Speech models<br/>OmniVoice, Chatterbox, ZONOS3-Mini, HolosTTS, ..."]
  runner["Acceptance runner<br/>behave, fork only"]
  driver["Headless app driver<br/>Rust, fork only"]
  locales[("Locale files<br/>crates/desktop/locales")]
  cases[("Shared stress cases<br/>JSON")]

  user -->|types, presses the button or Ctrl+'| app
  app -->|stored text, marks unchanged| engine
  engine -->|marks in each model's form| models
  runner -->|JSON commands over stdin| driver
  driver -->|runs Speak headless with the app's sources| app
  runner -->|imports normalize, take_marks| engine
  runner -->|reads| locales
  app -.->|Rust tests read| cases
  engine -.->|pytest reads| cases
```

Component view inside the desktop app:

```mermaid
flowchart TB
  subgraph speak["speak.rs"]
    head["text_panel head<br/>stress button"]
    row["language_row<br/>stress hint, action line"]
    handlers["stress handlers<br/>button, shortcut"]
  end
  stress["stress.rs<br/>words, marks,<br/>target vowel, action edit"]
  textarea["components::TextArea<br/>+ on_physical, on_key"]
  marks["marks.rs<br/>guide texts"]
  rune["vendored Rune, unchanged<br/>text_input, on_physical_input,<br/>undo_group"]
  locales[("locales/*.json")]

  head --> handlers
  handlers --> stress
  textarea --> rune
  speak --> textarea
  speak --> stress
  row --> locales
  marks --> locales
  handlers -->|undo_group edit| rune
```

One **stress shortcut**:

```mermaid
sequenceDiagram
  actor U as User
  participant R as Rune text_input
  participant H as speak.rs handler
  participant S as stress.rs
  participant E as TextEdit (s.speak.text)
  U->>R: Ctrl/Cmd+' with the caret before у of мука
  R->>H: on_physical_input(Quote)
  H->>S: target vowel for the selection
  S-->>H: an eligible target vowel, or none
  opt an eligible target vowel
    H->>S: action edit for the word
    S-->>H: word range, new word, letter map
    H->>E: undo_group: select word, insert new word, restore caret and selection by letter
  end
  H-->>R: true (press claimed)
  R-->>U: shows му́ка, which the text box now holds
```

### D1. Write a real accent into the stored text

The action inserts U+0301 after the vowel, as the owner asked. The engine already reads it for every model, and the text
box draws it with no help from the app. Copy, `speak-text.txt` and Generate need no change: they take what the box
holds. A typed `+` stays visible as typed until an action on its **word** replaces or removes it.

Alternative: keeping `+` and drawing it as an accent with `El::replace_ranges`, the plan until the owner's answer.
Rejected by the owner: it needed a Rune patch for double-click.

### D2. One mark-reading module in Rust, pinned to the engine by shared cases

New `crates/desktop/src/ui/stress.rs` holds pure functions with no UI:

- `applies(lang)`: `uk`, `ru`, `be`.
- Letters as the engine sees them. The engine reads marks after NFC. The app keeps byte offsets into the **stored
  text**, so it never rewrites it. It splits the text before each character that NFC never joins with what comes before
  it: one with combining class 0 that cannot combine with a character before it (NFC quick check not Maybe) and whose
  canonical decomposition starts with such a character. So the Kelvin sign starts its own segment. It builds each
  segment's NFC from the per-character functions of `unicode-normalization` (canonical decomposition, combining class,
  `compose`) and keeps the stored bytes behind each resulting character: a composed character covers every character
  it absorbed, and a mark that NFC leaves alone keeps its own bytes. For example, е with a combining diaeresis and a
  combining acute gives `ё`, covering the first two characters, and the acute with its own bytes. The result is the
  engine's NFC of the whole text: the crate has a later Unicode than the engine's Python (16.0), so a code point
  unassigned in Unicode 16, by `unicode-general-category`, has combining class 0. `unicode-normalization` (MIT or Apache-2.0) is already in `Cargo.lock` through `rmcp` in
  `crates/mcp` and new to the desktop crate. A combining grave on е or и becomes `ѐ` or `ѝ`, a breve on у becomes `ў`,
  and the Kelvin sign `K` becomes `K`. None of `ѐ`, `ѝ` and `ў` is in the engine's vowel set, and `ѐ` and `ѝ` also end
  a **word**.
- The text the engine reads. Before reading marks, `stress.rs` follows the steps `generate` and `_normalize` take
  before `take_marks`, in the same order, and keeps byte offsets into the **stored text** throughout:
  1. the outer spaces that Generate trims are left out;
  2. text over 2000 characters is cut where `_pieces` cuts it, each piece trimmed;
  3. NFC, as above;
  4. every U+E000 already in the text is skipped, since `_normalize` removes it;
  5. each match of `_PHONEMES` in the result counts as one sign that is not a letter.

  `_SENTENCE_START` looks back at most 20 characters of that text, as `take_marks` does.

  Its `\w`, `\d` and `[^\W\d_]` are Python's classes, which Rust's `char` methods do not match. `stress.rs` builds them
  from `unicode-general-category` (Apache-2.0, already in `Cargo.lock` through `rmcp`), the second new direct
  dependency of the desktop crate. It also tells which signs are newer than the engine's Unicode.
- `words(text)`: **words** split as `_RUN` splits them after graves are dropped. Cyrillic letters, apostrophes,
  acutes, graves and each `+` that `_PLUS` takes form a **word**; anything else, another `+` included, ends one. Each **word** comes with its byte range.
- `stressed(word)`: the stressed vowels and the marks that make them, by the rules of `_PLUS`, `_SPACING_ACUTE`
  and `_read`, including `_SENTENCE_START` for capitals. A capital that a `+` or acute hides is reported as hidden. A
  `+` that `_PLUS` takes but `_read` drops (`+О`, the only letter of a capital **word**) is reported as no stress.
- `target(text, selection)`: the edit of the **target vowel** for the button and the shortcut, or none. A `+` that `_PLUS` takes before a
  vowel and the marks after the vowel count as part of it. It must be eligible: the engine must read a stress from an acute
  after it. That rules out the lone letter of a one-letter capital **word**, and a vowel with a mark that NFC moves
  ahead of the acute, such as a dot below.
- `capital_mark(text, word)`: the capital that `_read` takes as the stress once every `+` and acute is left out of the
  **word**, or none. It covers a capital read today and one that another mark hides.
- `action`, private to `target`, builds that `Edit { range, word }`: the new **word**, with `Edit::map` from old to new
  positions.

The **shared stress cases** live in `engine/tests/stress_cases.json`. Each case has a text as typed (outer spaces
included), a language, the expected **words** with their stressed vowels, and the text `normalize` gives HolosTTS. They
cover the list in `specs/stress-marks`. A pytest trims each text as Generate does, cuts it with `_pieces` when it is
long, takes each piece through the steps `_normalize` takes before `take_marks`, and checks the **words** and stressed
vowels `take_marks` returns. It then compares `normalize(text.strip(), lang, backend="holos")` with the case's HolosTTS
text. That text pins what later steps do, such as spelling out numbers: for `2уг+ол` it is `дваугол`, with no stress
(Risks). A Rust unit test in `stress.rs` reads the cases with `include_str!`, passes each text as typed, checks the
**words** and stressed vowels, and fails if it finds no cases. The engine owns the rule; the app follows it (ADR 0003).

Alternatives:

- Asking the engine over IPC. Rejected: the engine may not be running, and a round trip per keystroke is too slow for
  the button's state.
- Generating Rust tables from Python. Rejected: heavier than one JSON file for a rule of about 60 lines.
- Normalizing the whole text to NFC before reading. Rejected: every byte offset would then need a map back to the
  **stored text**. Normalizing segment by segment, split where NFC never joins, gives the same reading and keeps the
  offsets.

Sentence starts agree, except for the segmenting in Risks, because the app reads the same prepared text, prepared in the
same order. The engine reads marks before numbers are spelled out, so numbers play no part in reading. Phoneme groups, Generate's trim, the 20-character
look-back and the order of the steps do matter. For example, `[B EY1 S] МінОборони.` reads the capital О as the stress
only because the group counts as one sign, and `[K EY1] МінОборони.` written with the Kelvin sign does so only because
NFC runs before the groups are found.

### D3. The Stress action is one replacement of the word

`action` builds the new **word** from the old one. A vowel is stressed, for the action, when it has an acute (U+0301,
`´`, `ˊ`) or is a **capital mark** the engine reads today. A typed `+` alone does not count: the button turns it into an
accent. Only a `+` that `_PLUS` takes is ever removed; any other `+` separates **words** and stays.

- On a vowel that is not stressed:
  - every `+` and acute of the **word** goes, and its **capital mark** is lowercased;
  - the grave on the **target vowel** goes;
  - U+0301 is put after the vowel's letter.
- On a stressed vowel:
  - that vowel's acutes and `+` go;
  - if no other mark remains, the **word**'s **capital mark** is lowercased, the vowel itself or another;
  - other marks stay.
- Every other letter keeps its case, and graves elsewhere stay. So `А́О` becomes `АО`, not `аО`: all-caps **words** and
  names in mid-sentence have no **capital mark**.

The handler applies it in one undo group and puts the caret and selection back through `map` inside the same group,
so Redo restores them too. A position just after the **target vowel** maps to after its accent:

```rust
s.speak.text.undo_group(|t| {
    t.set_selection(edit.range.start, edit.range.end);
    t.insert(&edit.word);
    t.set_selection(edit.map(old_start), edit.map(old_end));
});
```

The handler runs only for an eligible **target vowel** (D2), whichever trigger starts it.

A **target vowel** is also not eligible when its edit cannot give the right reading: read again, the new text would
not have the intended stress, would have a second main stress in the **word**, or would split or join **words**, as can
happen when removing a mark lets NFC join a sign to a letter or turns a literal `+` into a mark. The button is then
greyed out and the shortcut changes nothing.

Alternative: editing only the bytes that change (several inserts and deletes). Rejected: the same result with more
code. A word-sized replacement is already one undo step.

### D4. Two triggers, one handler

- **Stress button.** `icon_button_if(p, "speak-stress", &icons::STRESS, &tf("speak.stress_button", keys), enabled,
  ...)` goes in the head, between the Clear/Open group and **Marks**, and is shown only when `applies(language(s))`.
  `icon_button_if` uses one text for both the tooltip and the screen-reader label. An enabled button is in the Tab
  order and Space or Enter presses it; a disabled one is not focusable, as for Undo. The press handler acts on
  `target(...)` from the edit's kept selection and then sets `focused = true`, as Undo does.
  `icons::STRESS` is a new `stroke_icon!`: a Cyrillic а with an acute, in the style of the other 16 px stroke icons.
- **Stress shortcut.** `TextArea` gets `on_physical`, wired to `El::on_physical_input` on the text input. The
  handler acts on a press of `PhysicalKeyCode::Quote` with `mods.cmd && !mods.shift && !mods.alt`, when the language
  applies and the edit is not composing (`is_composing()`). It returns `true` even with no **target vowel**, so
  nothing is typed and no logical event follows. It acts once per press: an auto-repeat of the held key is claimed
  the same way but changes nothing, so holding the shortcut does not switch the accent on and off. Matching the
  physical press covers every case:
  - `Command('\'')` on a US layout, and after Rune's remap of Ctrl+Э off macOS;
  - `Command('э')` on macOS, and `Command('ä')` on German;
  - no logical event at all, as for the US-International dead key.

  An apostrophe typed by another key (Digit4 on French) is not the shortcut. For input with no physical key (a script,
  `Runtime::key`), `TextArea` also gets `on_key`, run before its Ctrl/Cmd+Enter check, which takes
  `Key::Command('\'')` only when `tx.physical_key()` is `None`.
- These two builder methods are `TextArea`'s only change; other text boxes do not use them.

### D5. Key names come from a function of the platform

`fn stress_keys(platform) -> &str` returns `"Ctrl+'"` or `"Cmd+'"`. The
platform is a value in the app's state, set once at start from `cfg!(target_os = ...)`. The tooltip, the **action
line** and the guide read it from there, so the driver can set it and observe the real tooltip and caption nodes for
macOS on Linux CI. `UNDO_KEYS` and `REDO_KEYS` stay as they are. The tooltip names the US key `'`. On a non-US layout
that key carries another character (Ä on German, ù on French), so the name is right only for US-style keyboards (see
Risks).

### D6. No Rune patch; editing around an accent stays Rune's

The caret, Backspace, Delete, word motion and double-click treat an accent the action wrote as they treat a typed or
pasted one today. The change adds no rule of its own there, and `crates/desktop/vendor` is not touched.

### D7. Captions and guide

- `language_row`: the Russian branch also takes `be`, with `з+амак` as `{word}`. After the **stress hint** (or
  `speak.stress_exact`), for a **stress language** and only when Book is not shown, the **action line**
  `tf("speak.stress_action", [("keys", ..)])` follows in the same caption style.
- `marks.rs`: the guide's two Word stress lines stay as they are. When `applies(language(s))`, one more line,
  `tf("speak.guide_stress_keys", [("keys", ..)])`, follows them.
- New English texts, for the owner to review in the PR:
  - `speak.stress_button`: "Stress this vowel ({keys})"
  - `speak.stress_action`: "Or put the caret before the stressed vowel and press {keys}."
  - `speak.guide_stress_keys`: "In the text box, press {keys} to put or remove the accent on a vowel, also to fix a word
    that Exact Ukrainian stress got wrong."
- `speak.stress_hint`, `speak.stress_exact` and `speak.model_holos` stay as they are.
- Each new or changed key lands in all 16 locales in the commit that first uses it, with the English placeholders.
  The existing locale tests (`crates/desktop/src/i18n.rs`) fail on a key that a locale lacks or whose placeholders
  differ, so every commit stays green.

### D8. Acceptance tests in the fork: behave with a headless app driver

`acceptance-tests/` (fork only, `stack: python`) follows the spec-as-source layout: the extracted Gherkin, behave, and
an HTML report. Its ignore rules live in `acceptance-tests/.gitignore`, not in the root `.gitignore`. Its steps reach
the system three ways:

- **App scenarios** (`stress-marks` stored and shown text, `stress-placement`, `stress-hint` captions): through a
  **headless app driver** in `acceptance-tests/driver/`.
  - **Build.** A Rust program with its own empty `[workspace]`, so the root `Cargo.toml` stays as it is. It compiles
    the desktop app's sources through `#[path]` modules. It mirrors the crate-root modules, the `engine` alias, the
    assets and the direct dependencies of `crates/desktop/src/main.rs`, and the root manifest's patches (the vendored
    Rune and winit). It runs the real view in `Runtime::with_text`, as the app's own UI tests do. When the desktop
    crate gains a direct dependency or a module (`unicode-normalization`, `stress.rs`), the driver's manifest and
    modules follow in the same task group.
  - **Isolation.** Before it builds `AppState`, each driver process sets `MIMVOX_DATA` to a new absolute temporary
    folder. It gives the runtime its own `MemoryClipboard` (`Runtime::use_clipboard`). It is not a scripted run, so
    `speak::settle` saves as the app does, but never into the user's data folder.
  - **Engine.** The app's real `engine-client` transport talks to a recording fake engine process, based on
    `crates/desktop/examples/fake_engine.py`. Its speech model lists Russian, Ukrainian, Belarusian and English and
    reads the mark `laugh`, and the driver selects it. The recorder behind `shell::request` exists only under `cfg(test)`.
  - **Commands** (JSON on stdin):
    - set the language, mode, platform, keyboard layout and text;
    - place the caret or a selection by letters;
    - press keys, each as a logical event plus a physical key (`Runtime::key_with`), or as a physical press alone
      (`Runtime::physical_input`);
    - click a letter, or Tab and press Space;
    - press a button by its key, or open the guide under **Marks**;
    - paste, copy, generate, undo and redo.
  - **Observations** (JSON on stdout):
    - the **stored text**;
    - the drawn text, from the Speak text box's entry in `Runtime::text_fits()`. Never the state's
      `TextEdit::display()`;
    - the caret and selection, and focus;
    - the element tree: button shown or enabled, tooltip, label, captions;
    - the clipboard;
    - `speak-text.txt`, read after a first settle, a later edit and a bounded wait for the background write;
    - the text the fake engine was asked to speak.
  - **Keyboard layouts.** A table gives the logical event a window sends for the apostrophe key (`Quote`) under the
    primary modifier, for each platform and layout:
    - US: `Command('\'')`;
    - US-International on Windows: a physical press alone, since Ctrl+' is a dead key there;
    - Russian, Belarusian and Ukrainian: `Command('\'')` off macOS (Rune's remap), `Command('э')` or `Command('є')`
      on macOS;
    - German: `Command('ä')` on macOS and `Command('\'')` elsewhere;
    - French: the apostrophe is on `Digit4`, which the negative scenario uses.
  - **Letter locator.** Step definitions turn "the "у" of "мука"" into byte offsets with the **word** rules of D2.
    They also accept "first", "last" and "fourth vowel", fragments that span several engine **words**
    (`пла̀щ‑пала́тка`) and a digit prefix (`2угол`).
- **Engine scenarios** (`A plus and an acute reach every model the same way`): import `normalize` from the engine and
  run it with each backend name.
- **Data scenarios** (locales; the **shared stress cases**): read the locale JSON files, and run the Rust and Python
  shared-case tests. The step checks that each run executed every case, so a filter that matches no test fails.

The window's own remap and real keyboards are checked by hand on each system.

Alternatives:

- Driving the real app through Rune's `--inspect-socket`. Rejected for CI: it needs a window and a GPU (the server
  has none), and it is Unix only. It stays useful for a manual check on the Mac.
- A `#[cfg(test)]` bridge inside `crates/desktop`. It is the fallback if the out-of-workspace driver cannot compile
  the app's sources (first task). It would have to stay out of the upstream PR, and a `cfg(test)` build does not save
  `speak-text.txt`, so that scenario would need its own check.

### D9. Engine test, no engine change

`engine/tests/test_stress_forms.py` checks, for `uk`, `ru` and `be` and each backend name `normalize` knows (`None`,
`omnivoice`, `chatterbox`, `zonos`, `holos` and the others in `backends/`), that `+` and U+0301 give the same text for
a stressed vowel without a grave. A second test reads `engine/tests/stress_cases.json`: the **words** and stressed
vowels from `take_marks` after the preparation steps, and each case's HolosTTS text from `normalize` on the trimmed
text (D2). Neither changes engine code.

## Risks / Trade-offs

- [The engine reads marks in prepared text (trim, pieces, NFC, U+E000 removed, phoneme groups); the app reads the
  **stored text**] → `stress.rs` follows each preparation step in the engine's order while keeping offsets (D2). The
  shared cases include the decomposed `м+ѝр` and `+ў`, a phoneme group before a name, one written with the Kelvin
  sign, a U+E000 between a digit and a plus, and a name after 21 leading spaces. The Python test also checks every
  case's HolosTTS text through `normalize`.
- [Accepted known gap: before `normalize`, Generate runs `segment_text` (`engine/src/mimvox_engine/tts.py`), which
  collapses whitespace, drops or cuts at mark tags and cuts the text into token-sized segments, and marks are read in
  each segment. A segment can so start a sentence that the **stored text** does not have, as after `[whisper]`, at a
  comma cut in a long sentence or after more than 20 spaces. The engine then reads the capital of a name such as
  `МінОборони` as a stress, and the app does not] → The user accepted it. Segment boundaries depend on each model's
  token counter, so the app does not mirror them. Only a capital inside a name at such a start differs.
- [Spelling out numbers loses the stress of a word that starts with a digit: `2уг+ол` becomes `дваугол`, and
  `put_marks` no longer finds `угол`, so no model gets that stress] → A known engine gap, outside this change. The
  user chose to keep the `о` of `2угол` a **target vowel**, as `take_marks` reads it. The case's HolosTTS text pins
  today's loss, so an engine fix shows up as a change to that case. A separate engine change can keep the stress.
- [Accepted known gap: a `+` and an acute do not always reach the models alike. A text over 2000 characters can be cut
  differently, because a piece starts only before a letter, and an acute can then keep a stress the `+` form loses.
  NFC moves a dot below ahead of an acute, so `она̣́` loses its accent while `он+ạ` keeps a stress] → The user accepted
  it; the engine does not change. The spec's rule leaves both out.
- [Known engine gap: a NUL that ends a word, anywhere in the text, makes `take_marks` return a vowel index past the
  word, with or without a capital stress. `normalize` then raises `IndexError` for OmniVoice and the other models that
  get a capital; HolosTTS, Chatterbox and Russian ZONOS3-Mini get an acute after the last letter] → An engine bug that
  exists without this change; the engine does not change. No vowel of such a word can take a stress through the Stress
  action, which would give it a second one; removing a mark stays possible. The app does not crash, and reads a capital
  there as the stress (`замОк`), which the engine does not. The user accepted the case of a NUL at the very end with a
  capital stress; the wider case, found in review, awaits the user's answer.
- [A dead key may stay pending in the system after the app takes Ctrl+' on Windows' US-International layout] → A
  check by hand on that layout: the next letter typed after the shortcut must come out plain.
- [Tooltip key name on non-US keyboards (Ä on German, ù on French)] → The shortcut follows the key's place, and the
  tooltip names it as the US `'`, like other apps' Ctrl+' shortcuts. Revisit if users report it.
- [Fonts: U+0301 over a capital Cyrillic vowel could clip at the editor's 25 px line height] → The app bundles Noto
  Sans on every OS, so a screenshot check of `за́мок`, `ЗА́МОК` and `а̀втомо̀того́нщих` covers it.
- [A real accent leaves the app with Copy, where a `+` did before] → The owner asked for it. It is what a pasted acute
  does today.
- [`2угол` with an accent on `у` or `о` loses the stress when the number is spelled out] → The same known engine gap as
  for `2уг+ол` above.
- [Input methods, Cut] → The shortcut does nothing while an input method is composing (unit test). Cut takes the
  **stored text**, as Copy does.
- [The headless driver must compile the app's sources outside the workspace] → Done: the spike (task 1.2) compiled.
- [A test run could overwrite the user's draft and settings] → Each driver process has its own data folder and
  clipboard (D8).

## Migration Plan

- No data migration: the API and what each model gets are unchanged.
- Order:
  1. This change's planning artifacts in the fork.
  2. The issue with the mockup and the owner's answer (done, #488).
  3. A branch from `upstream/master` with the code, `docs/usage.md` and 16 changelogs.
  4. The fork's acceptance suite against that branch.
  5. A PR with screenshots in its first comment.
- The PR leaves out `openspec/`, `glossary/`, `adr/`, `acceptance-tests/` and `docs/superpowers/`.
- Rollback: revert the PR. Nothing persisted depends on it.

## Open Questions

- Final wording of the four English texts (D7), in the review of the PR.
