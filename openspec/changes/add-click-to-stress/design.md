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

- `El::replace_ranges` on a `text_input` draws text over byte ranges of the edit without changing it. The runtime
  applies these view-level replacements to a clone of the edit while it builds the view and handles input
  (`ViewEditOverrides`), so Backspace, Delete and arrow keys see them. The state's own `TextEdit::display()` does not
  include them. What is drawn can be read from `Runtime::text_fits()`.
- A **display replacement** is atomic. The caret steps over it in one move, and Backspace or Delete remove it whole.
  Word motion (`prev_word_in`/`next_word_in` in `rune-edit`) and double-click (`unit_at` in the vendored
  `runtime/selection/click.rs`) treat it as a word of its own. A new replacement does not move a caret that already
  stands inside its range. Rune snaps the caret only in its own key handling, so the app's direct edits (Marks
  insertion in `marks.rs::insert`) would still read the old position.
- `El::on_input_press` sees a primary press before Rune does, with `mods()` (`cmd` is ⌘ on macOS and Ctrl elsewhere),
  `clicks()` and `glyph_offset()`. Returning `true` claims the press and leaves focus, caret and selection untouched.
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

The decisions come from the user's grill-me answers, the council round (`proposal.council.md`) and an independent
review of the plan. Specs: `specs/stress-display`, `specs/stress-placement`, `specs/stress-hint`. ADR 0003 (which
supersedes ADR 0001) and ADR 0002 constrain this design.

## Goals / Non-Goals

**Goals:**

- Draw a `+` from which the engine reads a stressed vowel as a **drawn accent** in a **stress language**, keeping the
  **stored text** byte for byte.
- Add the **Stress action** through the **stress button**, the **stress shortcut** and the **stress-click**: one
  **main stress** per **word**, one undo step, the caret and selection kept.
- Read marks in the app exactly as the engine does, and pin it with the **shared stress cases**.
- Add the **action line**, the Belarusian **stress hint** and the guide texts, in 16 locales.
- Executable acceptance tests for all three specs, kept in the fork.

**Non-Goals:**

- Any change to the engine's behaviour, to the API or MCP, to Book, or to Edit's line editors.
- Whole-word Ctrl/Alt+arrow motion over a stressed vowel. Word motion stops there, as it stops at a typed `+` today.
- Announcing the result of a **Stress action** to screen readers beyond the button's label.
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

  user -->|types, stress-clicks, presses Ctrl+'| app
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
    handlers["stress handlers<br/>button, shortcut, stress-click"]
  end
  stress["stress.rs<br/>words, marks, target vowel,<br/>action edit, drawn accents"]
  textarea["components::TextArea<br/>+ replace_ranges, on_press,<br/>on_physical, on_key"]
  marks["marks.rs<br/>guide texts"]
  rune["vendored Rune<br/>text_input, replace_ranges,<br/>on_input_press, on_physical_input,<br/>undo_group, Patch 7"]
  locales[("locales/*.json")]

  head --> handlers
  handlers --> stress
  textarea --> rune
  speak -->|drawn accents per frame| textarea
  speak --> stress
  row --> locales
  marks --> locales
  handlers -->|undo_group edit| rune
```

One **stress-click**:

```mermaid
sequenceDiagram
  actor U as User
  participant R as Rune text_input
  participant H as speak.rs handler
  participant S as stress.rs
  participant E as TextEdit (s.speak.text)
  U->>R: Ctrl/Cmd+click on у of му́ка
  R->>H: on_input_press(mods.cmd, glyph_offset)
  H->>S: target at the glyph (a + reports its vowel)
  S-->>H: an eligible target vowel, or none
  alt an eligible target vowel in a stress language
    H->>S: action edit for the word
    S-->>H: word range, new word, letter map
    H->>E: undo_group: select word, insert new word, restore caret and selection by letter
    H->>E: focused = true
    H-->>R: true (press claimed)
  else anything else
    H-->>R: false (ordinary click)
  end
  R->>S: next frame: drawn accents for the stored text
  S-->>R: ranges (+у → у́)
  R-->>U: shows му́ка
```

### D1. Keep `+` and draw it with view-level replacements

Each frame, the view calls `stress::drawn(text, language)`. For every `+` from which the engine reads a stressed vowel
`V` (D2), it returns one range with the display text `V` + U+0301. The range runs from the `+` over `V` and over every
mark right after `V`: U+0301, `´`, `ˊ` and U+0300. So `м+у́ка`, `м+у´ка` and `м+у̀ка` all show `му́ка`, and Backspace
or Delete leave no mark behind. A `+` from which the engine reads no stress gets no range: `2+угол`, `+О`, and `м+ѝр`
with a combining grave, which NFC joins into `ѝ`. `TextArea` passes the list to `text_input(...).replace_ranges(list)`.
In other languages the list is empty. The **stored text** never changes, so Copy, `speak-text.txt` and Generate need no
change. Because the replacement is atomic, Backspace and Delete remove the whole range and the caret steps over it, as
the spec asks.

A new range can surround the caret, as when the user types `+` before `у` in `мука` (caret at byte 3, range 2..5).
`speak::settle` therefore runs `stress::snap(&mut s.speak.text, &ranges)` on every pass, outside the scripted check:
- a caret strictly inside a range moves to the range's start, just before the stressed vowel;
- a selection's start moves to the start of the range around it, and its end moves to that range's end.

It runs before any direct edit reads `range()`, so Marks insertion and the Stress action see the snapped position.

Alternatives:

- `TextEdit::set_replacements` on the state's edit. Rejected: it must be redone after every edit, undo, redo, file
  open and language change. A view-level list is a pure function of state.
- Keeping U+0301 in the edit and converting at Copy, save and Generate. Rejected: a typed `+` would have to be
  rewritten while typing (an extra undo step, IME trouble), and a pasted acute could no longer be told from a `+`.
- Concealing the `+` and replacing only the vowel. Rejected: the vowel's replacement is still atomic, and Backspace
  would leave a concealed `+` behind, which then shows as a stray plus.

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
  combining acute gives `ё`, covering the first two characters, and the acute with its own bytes. The result is NFC of
  the whole text. `unicode-normalization` (MIT or Apache-2.0) is already in `Cargo.lock` through `rmcp` in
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
- `words(text)`: **words** split as `_RUN` splits them after graves are dropped. Cyrillic letters, apostrophes,
  marks and graves form a **word**; anything else ends one. Each **word** comes with its byte range.
- `stressed(text, word)`: the stressed vowels and the marks that make them, by the rules of `_PLUS`, `_SPACING_ACUTE`
  and `_read`, including `_SENTENCE_START` for capitals. A capital that a `+` or acute hides is reported as hidden. A
  `+` that `_PLUS` takes but `_read` drops (`+О`, the only letter of a capital **word**) is reported as no stress.
- `eligible(text, vowel)`: whether a `+` before this vowel would give a stress. That is true when `_PLUS` would read
  a `+` there and `_read` would keep the stress. So the `у` of `2угол` is not eligible, its `о` is, and the `О` of a
  one-letter capital **word** is not.
- `target(text, selection)`: the **target vowel** for the button and the shortcut, or none. It is found as the spec
  says and must be `eligible`. `target_at(text, offset)` does the same for the glyph under a **stress-click**: a vowel,
  or a `+` whose vowel is eligible.
- `action(text, vowel) -> Edit { range, word, map }`: the new **word** and a map from old to new letter positions.
- `drawn(text, lang)` and `snap(edit, ranges)`: the replacements and the caret rule of D1.

The **shared stress cases** live in `engine/tests/stress_cases.json`. Each case has a text as typed (outer spaces
included), a language, the expected **words** with their stressed vowels, and the text `normalize` gives HolosTTS. They
cover the list in `specs/stress-display`. A pytest trims each text as Generate does, cuts it with `_pieces` when it is
long, takes each piece through the steps `_normalize` takes before `take_marks`, and checks the **words** and stressed
vowels `take_marks` returns. It then compares `normalize(text.strip(), lang, backend="holos")` with the case's HolosTTS
text. That text pins what later steps do, such as spelling out numbers: for `2уг+ол` it is `дваугол`, with no stress
(Risks). A Rust unit test in `stress.rs` reads the cases with `include_str!`, passes each text as typed, checks the
**words** and stressed vowels, and fails if it finds no cases. The engine owns the rule; the app follows it (ADR 0003).

Alternatives:

- Asking the engine over IPC. Rejected: the engine may not be running, and a round trip per keystroke is too slow for
  drawing.
- Generating Rust tables from Python. Rejected: heavier than one JSON file for a rule of about 60 lines.
- Normalizing the whole text to NFC before reading. Rejected: every byte offset would then need a map back to the
  **stored text**. Normalizing segment by segment, split where NFC never joins, gives the same reading and keeps the
  offsets.

Sentence starts agree because the app reads the same prepared text, prepared in the same order. The engine reads marks
before numbers are spelled out, so numbers play no part in reading. Phoneme groups, Generate's trim, the 20-character
look-back and the order of the steps do matter. For example, `[B EY1 S] МінОборони.` reads the capital О as the stress
only because the group counts as one sign, and `[K EY1] МінОборони.` written with the Kelvin sign does so only because
NFC runs before the groups are found.

### D3. The Stress action is one replacement of the word

`action` builds the new **word** from the old one:

- On a vowel without a mark:
  - every `+`, acute (U+0301, `´`, `ˊ`) and capital read as the stress is removed or lowercased;
  - so is a hidden capital;
  - the grave on the **target vowel** goes;
  - a `+` is put before the vowel.
- On a vowel with a mark:
  - that vowel's `+` and acutes go, and its capital is lowercased;
  - a capital the removed mark was hiding is lowercased too;
  - other marks stay.
- Graves elsewhere and letters' case otherwise are left as they are. Names in mid-sentence and all-caps **words** keep
  their capitals, because `stressed` never reports those capitals as marks.

The handler applies it in one undo group and puts the caret and selection back through `map` inside the same group,
so Redo restores them too:

```rust
s.speak.text.undo_group(|t| {
    t.set_selection(edit.range.start, edit.range.end);
    t.insert(&edit.word);
    t.set_selection(edit.map(old_start), edit.map(old_end));
});
```

The handler runs only for an eligible **target vowel** (D2), whichever of the three triggers starts it.

Alternative: editing only the bytes that change (several inserts and deletes). Rejected: the same result with more
code. A word-sized replacement is already one undo step.

### D4. Three triggers, one handler

- **Stress button.** `icon_button_if(p, "speak-stress", &icons::STRESS, &tf("speak.stress_button", keys), enabled,
  ...)` goes in the head, between the Clear/Open group and **Marks**, and is shown only when `applies(language(s))`.
  `icon_button_if` uses one text for both the tooltip and the screen-reader label. An enabled button is in the Tab
  order and Space or Enter presses it; a disabled one is not focusable, as for Undo. The press handler acts on
  `target(...)` from the edit's kept selection and then sets `focused = true`, as Undo does.
  `icons::STRESS` is a new `stroke_icon!`: a Cyrillic а with an acute, in the style of the other 16 px stroke icons.
- **Stress shortcut.** `TextArea` gets `on_physical`, wired to `El::on_physical_input` on the text input. The
  handler acts on a press of `PhysicalKeyCode::Quote` with `mods.cmd && !mods.shift && !mods.alt`, when the language
  applies and the edit is not composing (`is_composing()`). It returns `true` even with no **target vowel**, so
  nothing is typed and no logical event follows. Matching the physical press covers every case:
  - `Command('\'')` on a US layout, and after Rune's remap of Ctrl+Э off macOS;
  - `Command('э')` on macOS, and `Command('ä')` on German;
  - no logical event at all, as for the US-International dead key.

  An apostrophe typed by another key (Digit4 on French) is not the shortcut. For input with no physical key (a script,
  `Runtime::key`), `TextArea` also gets `on_key`, run before its Ctrl/Cmd+Enter check, which takes
  `Key::Command('\'')` only when `tx.physical_key()` is `None`.
- **Stress-click.** `TextArea` gets `on_press`, wired to `on_input_press`. The handler acts when `press.clicks() == 1`,
  `mods.cmd && !mods.shift && !mods.alt`, the language applies and `target_at(text, glyph_offset())` gives an eligible
  vowel. It then sets `focused = true` and returns `true`. Otherwise it returns `false`, and Rune handles the press as
  an ordinary click, as for the `у` of `2угол`. On macOS, Ctrl+click stays the system's secondary click, and the
  gesture is ⌘-click (`mods.cmd`).
- `TextArea` also gets `replace_ranges` (D1). These four builder methods (`replace_ranges`, `on_press`, `on_physical`
  and `on_key`) are its only change; other text boxes do not use them.

### D5. Key names come from a function of the platform

`fn stress_keys(platform) -> (click, shortcut)` returns `("Ctrl+click", "Ctrl+'")` or `("Cmd+click", "Cmd+'")`. The
platform is a value in the app's state, set once at start from `cfg!(target_os = ...)`. The tooltip, the **action
line** and the guide read it from there, so the driver can set it and observe the real tooltip and caption nodes for
macOS on Linux CI. `UNDO_KEYS` and `REDO_KEYS` stay as they are. The tooltip names the US key `'`. On a non-US layout
that key carries another character (Ä on German, ù on French), so the name is right only for US-style keyboards (see
Risks).

### D6. Patch 7 in the vendored Rune: double-click selects the whole word

In `runtime/selection/click.rs::unit_at`, the `Unit::Word` branch returns the replacement's range when the hit is on a
replacement. The patch skips that early return when two things hold:
- the replacement's display text is one letter followed only by combining marks;
- that letter belongs to a longer word. Skipping combining marks and U+E000, the nearest character before or after
  the replacement is a letter, or an apostrophe (`'`, `’`, `ʼ`) with a letter beyond it (again skipping combining marks
  and U+E000). So `мо̀я́.` counts: before `я́` come U+0300 and then `о`. So does `он\uE000а́.` with a literal
  U+E000, which the engine removes, reading one word `она` (D2).

Selection then falls through to the existing word selection over the display text, which already treats `му́ка` as
one word. The regression test for `п’є́.` shows whether that selection also joins letters across an apostrophe. If it
does not, Patch 7 also extends the selection over the apostrophe and the letters beyond it. Rune's word selection
stops at U+E000, a private-use character, so Patch 7 extends the selection over a U+E000 and the letters beyond it,
but only when the next letter belongs to the same engine **word** by D2's word rule. In `он+а\uE000X.` the selection
stays `он+а` in stored bytes: the engine reads only `она`, and the Latin `X` ends the **word**.

The patched lines carry `PATCH` comments, and `crates/desktop/vendor/README.md` gets a "Patch 7" section. The
regression tests (`му́ка`, `Він п’є́.`, `Это мо̀я́.` and `Это он\uE000а́.`) live in `crates/desktop` and use the
headless runtime, because the vendored crate is outside the workspace and its own tests do not run in CI. The app uses
no other replacements in text inputs today.

Alternatives:

- Claiming a double-click in `on_input_press` and setting the word selection in the app. Rejected: claiming clears
  the multi-click run, which breaks double-click-drag and triple-click on that vowel.
- Vendoring `rune-edit` to fix word motion too. Rejected by the user: it would be a third vendored crate (about 13k
  lines) for a behaviour that matches today's `+`.

### D7. Captions and guide

- `language_row`: the Russian branch also takes `be`, with `з+амак` as `{word}`. After the **stress hint** (or
  `speak.stress_exact`), for a **stress language** and only when Book is not shown, the **action line**
  `tf("speak.stress_action", [("click", ..), ("keys", ..)])` follows in the same caption style.
- `marks.rs`: `speak.guide_stress_text` and `speak.guide_stress_exact` move from `t` to `tf`, with `{click}` and
  `{keys}`.
- New and changed English texts, for the owner to review in the issue:
  - `speak.stress_button`: "Stress this vowel ({keys})"
  - `speak.stress_action`: "Or {click} the stressed vowel, or press {keys} with the caret before it."
  - `speak.guide_stress_text`: "Put + before the stressed vowel, or write that vowel as a capital or with an acute
    accent. In the text box, {click} a vowel or press {keys} to set, move or remove its stress. Works in Ukrainian,
    Russian and Belarusian."
  - `speak.guide_stress_exact`: "Exact Ukrainian stress (HolosTTS) sets the stress itself; if a word comes out wrong,
    {click} its stressed vowel or type + before it."
- `speak.stress_hint`, `speak.stress_exact` and `speak.model_holos` stay as they are.
- Each new or changed key lands in all 16 locales in the commit that first uses it, with the English placeholders.
  The existing locale tests (`crates/desktop/src/i18n.rs`) fail on a key that a locale lacks or whose placeholders
  differ, so every commit stays green.

### D8. Acceptance tests in the fork: behave with a headless app driver

`acceptance-tests/` (fork only, `stack: python`) follows the spec-as-source layout: the extracted Gherkin, behave, and
an HTML report. Its ignore rules live in `acceptance-tests/.gitignore`, not in the root `.gitignore`. Its steps reach
the system three ways:

- **App scenarios** (`stress-display` editing and drawing, `stress-placement`, `stress-hint` captions): through a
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
    reads the mark `laugh`, and the driver selects it, so that item of **Marks** is enabled because the model reads it
    in Russian. The recorder behind `shell::request` exists only under `cfg(test)`.
  - **Commands** (JSON on stdin):
    - set the language, mode, platform, keyboard layout and text;
    - place the caret or a selection by letters;
    - press keys, each as a logical event plus a physical key (`Runtime::key_with`), or as a physical press alone
      (`Runtime::physical_input`);
    - click, stress-click or double-click a letter, or Tab and press Space;
    - press a button by its key, open **Marks** and insert a named mark;
    - paste, copy, generate, undo and redo.
  - **Observations** (JSON on stdout):
    - the **stored text**;
    - the drawn text, from the Speak text box's entry in `Runtime::text_fits()`. Never the state's
      `TextEdit::display()`, which lacks the view's replacements, so a missing `replace_ranges` would pass;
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
- [A dead key may stay pending in the system after the app takes Ctrl+' on Windows' US-International layout] → A
  check by hand on that layout: the next letter typed after the shortcut must come out plain.
- [Patch 7 may be refused upstream or conflict with a Rune bump] → It is a few lines in one function, marked
  `PATCH`, with its own README section. Without it, double-click on a stressed vowel selects that vowel only, and
  nothing else breaks.
- [Word motion stops at a stressed vowel] → The user accepted this as no worse than today's `+`. The specs say so.
- [Tooltip key name on non-US keyboards (Ä on German, ù on French)] → The shortcut follows the key's place, and the
  tooltip names it as the US `'`, like other apps' Ctrl+' shortcuts. Revisit if users report it.
- [Fonts: U+0301 over a capital Cyrillic vowel could clip at the editor's 25 px line height] → The app bundles Noto
  Sans on every OS, so a screenshot check of `за́мок`, `ЗА́МОК` and `а̀втомо̀того́нщих` in each locale covers it.
- [Screen readers read the drawn text (`му́ка`)] → That is the intended reading. The result of an action is not
  announced, which is an open question for the owner.
- [Drawing runs on every frame] → `drawn` is linear in the text. A unit test times it on a long marked text (20,000
  characters), and the driver times a long marked paste. No slowdown has been measured.
- [Input methods, Cut, right-to-left text] → The shortcut does nothing while an input method is composing (unit
  test). Cut takes the **stored text**, as Copy does. Clicks in mixed right-to-left and Cyrillic text are checked by
  hand.
- [The headless driver must compile the app's sources outside the workspace] → A spike comes first. The fallback is
  the `#[cfg(test)]` bridge (D8), and the `--inspect-socket` check on the Mac stays manual.
- [A test run could overwrite the user's draft and settings] → Each driver process has its own data folder and
  clipboard (D8).
- [Upstream owns the interface] → An issue with the English mockup goes first, brought in line with these decisions
  (caret kept on the same letters, graves, capitals). The PR follows after agreement.

## Migration Plan

- No data migration: `speak-text.txt`, the API and what each model gets are unchanged.
- Order:
  1. This change's planning artifacts in the fork.
  2. The issue with the mockup and the owner's agreement.
  3. A branch from `upstream/master` with the code, `docs/usage.md`, 16 changelogs and the Rune patch.
  4. The fork's acceptance suite against that branch.
  5. A PR with screenshots in its first comment.
- The PR leaves out `openspec/`, `glossary/`, `adr/`, `acceptance-tests/` and `docs/superpowers/`.
- Rollback: revert the PR. Nothing persisted depends on it.

## Open Questions

- Does the out-of-workspace **headless app driver** compile the desktop sources cleanly (a binary crate with
  `#[path]` modules)? If not, the `#[cfg(test)]` bridge is used (D8).
- Does Rune's word selection join `п’є́` across the apostrophe, or must Patch 7 extend it (D6)?
- Final wording of the four English texts (D7), and whether the owner wants an announcement after an action.
- Whether the owner accepts Patch 7, or prefers to leave double-click as Rune does it.
