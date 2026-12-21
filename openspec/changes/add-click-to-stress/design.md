## Context

Speak's text box is the app's `TextArea` component (`crates/desktop/src/ui/components.rs`) around Rune's `text_input`,
holding `s.speak.text`, a Rune `TextEdit`. Its head (`text_panel` in `crates/desktop/src/ui/speak.rs`) has Undo, Redo,
Clear, Open, the **Marks** button and the Text/Book switch. `language_row` shows the **stress hint** for Ukrainian
(`speak.stress_hint` with `співак+ом`, or `speak.stress_exact` with Exact Ukrainian stress) and Russian (`м+ука`), in
Text and in Book. The guide under **Marks** (`crates/desktop/src/ui/marks.rs`) opens only from Text mode.

The engine reads **stress marks** in `uk`, `ru` and `be` in `take_marks` and `_read`
(`engine/src/mimvox_engine/backends/omnivoice_stress.py`), after dropping graves. `normalize`
(`backends/omnivoice_text.py`) then hands each model the marks in its own form: a capital vowel, or U+0301 for
Chatterbox, HolosTTS and Russian ZONOS3-Mini. The app sends the **stored text** unchanged, and nothing in the app reads
marks today.

What the vendored Rune (`crates/desktop/vendor/rune-patched`, rev `2c23e0a`) and its `rune-edit` crate already give:

- `El::replace_ranges` on a `text_input` draws text over byte ranges of the edit without changing it. The runtime
  applies these view-level replacements to the edit while it handles input (`ViewEditOverrides`), so Backspace, Delete
  and arrow keys see them.
- A **display replacement** is atomic. The caret steps over it in one move, and Backspace or Delete remove it whole.
  Word motion (`prev_word_in`/`next_word_in` in `rune-edit`) and double-click (`unit_at` in the vendored
  `runtime/selection/click.rs`) treat it as a word of its own.
- `El::on_input_press` sees a primary press before Rune does, with `mods()` (`cmd` is ⌘ on macOS and Ctrl elsewhere),
  `clicks()` and `glyph_offset()`. Returning `true` claims the press and leaves focus, caret and selection untouched.
- A window turns a command chord on a key that types a non-ASCII letter into the US character of that physical key
  (`remap_non_ascii_command` in `window/keys.rs`): Ctrl+Э and Ctrl+Є arrive as `Key::Command('\'')`. Rune's editor
  binds only z, y, a, b, i, u, c and x, and the app binds Ctrl/Cmd+Enter, so `'` is free.
- `TextEdit::undo_group` makes several edits one undo step (`replace_text` uses it).
- The app's own UI tests run the whole view headless with `rune::runtime::Runtime::with_text` and the bundled Noto
  fonts, without a GPU (`licence.rs` tests).

The decisions come from the user's grill-me answers and the council round (`proposal.council.md`). Specs:
`specs/stress-display`, `specs/stress-placement`, `specs/stress-hint`. No ADRs exist yet (`adr/` is absent), so none
constrains this design.

## Goals / Non-Goals

**Goals:**

- Draw a `+` that the engine reads as a **stress mark** as a **drawn accent** in a **stress language**, keeping the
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
  textarea["components::TextArea<br/>+ replace_ranges, on_press, on_key"]
  marks["marks.rs<br/>guide texts"]
  rune["vendored Rune<br/>text_input, replace_ranges,<br/>on_input_press, undo_group,<br/>Patch 7: double-click"]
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
  S-->>H: vowel index, or none
  alt a vowel of a word in a stress language
    H->>S: action edit for the word
    S-->>H: word range, new word, letter map
    H->>E: undo_group: select word, insert new word
    H->>E: restore caret and selection by letter, focused = true
    H-->>R: true (press claimed)
  else anything else
    H-->>R: false (ordinary click)
  end
  R->>S: next frame: drawn accents for the stored text
  S-->>R: ranges (+у → у́)
  R-->>U: shows му́ка
```

### D1. Keep `+` and draw it with view-level replacements

Each frame, the view calls `stress::drawn(text, language)`. For every `+` the engine would read as a mark, it returns
the range `+V` (and `+V` plus its U+0301 when both are there) with the display text `V` + U+0301. `TextArea` passes the
list to `text_input(...).replace_ranges(list)`. In other languages the list is empty. The **stored text** never
changes, so Copy, `speak-text.txt` and Generate need no change. Because the replacement is atomic, Backspace and Delete
remove `+V` together and the caret steps over it, as the spec asks.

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
- `words(text)`: **words** split as `_RUN` splits them after graves are dropped. Cyrillic letters, apostrophes,
  marks and graves form a **word**; anything else ends one. Each **word** comes with its byte range.
- `stressed(text, word)`: the stressed vowels and the marks that make them, by the rules of `_PLUS`, `_SPACING_ACUTE`
  and `_read`, including `_SENTENCE_START` for capitals. A capital that a `+` or acute hides is reported as hidden.
- `target(text, selection)`: the **target vowel**, or none. A vowel before which `_PLUS` would not read a `+` is never
  a target.
- `action(text, vowel) -> Edit { range, word, map }`: the new **word** and a map from old to new letter positions.
- `drawn(text, lang)`: the replacements of D1.

The **shared stress cases** live in `engine/tests/stress_cases.json`: each case is a text, a language and the
expected **words** with their stressed vowels. They cover the list in `specs/stress-display`. A pytest reads them
through `take_marks`, and a Rust unit test in `stress.rs` reads them with `include_str!`. The engine owns the rule;
the app follows it.

Alternatives:

- Asking the engine over IPC. Rejected: the engine may not be running, and a round trip per keystroke is too slow for
  drawing.
- Generating Rust tables from Python. Rejected: heavier than one JSON file for a rule of about 60 lines.

The engine applies `_SENTENCE_START` to its own prepared text, after numbers are spelled out and long text is cut into
pieces. In rare cases its sentence start can differ from the text box's (see Risks).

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

The handler applies it as `s.speak.text.undo_group(|t| { t.set_selection(range); t.insert(&word) })`, then sets the
caret and selection back through `map`, so they stay on the same letters. A **word** right after a digit or a Latin
letter never reaches this point (D2).

Alternative: editing only the bytes that change (several inserts and deletes). Rejected: the same result with more
code. A word-sized replacement is already one undo step.

### D4. Three triggers, one handler

- **Stress button.** `icon_button_if(p, "speak-stress", &icons::STRESS, &tf("speak.stress_button", keys), enabled,
  ...)` goes in the head, between the Clear/Open group and **Marks**, and is shown only when `applies(language(s))`.
  `icon_button_if` uses one text for both the tooltip and the screen-reader label. A disabled button is not focusable,
  as for Undo. The press handler acts on `target(...)` and then sets `focused = true`, as Undo does.
  `icons::STRESS` is a new `stroke_icon!`: a Cyrillic а with an acute, in the style of the other 16 px stroke icons.
- **Stress shortcut.** `TextArea` gets `on_key`, which runs before its Ctrl/Cmd+Enter check. The handler takes
  `Key::Command('\'')` when `mods.cmd && !mods.shift && !mods.alt` and the language applies. With no
  **target vowel** it returns `true` and changes nothing, so the key is not typed. Rune's window layer already maps
  Ctrl+Э and Ctrl+Є to that event, so no patch is needed.
- **Stress-click.** `TextArea` gets `on_press`, wired to `on_input_press`. The handler acts when `press.clicks() == 1`,
  `mods.cmd && !mods.shift && !mods.alt`, the language applies and `glyph_offset()` is on a vowel of a **word** or on
  a `+` that has its vowel. It then sets `focused = true` and returns `true`; otherwise it returns `false`. On macOS,
  Ctrl+click stays the system's secondary click, and the gesture is ⌘-click (`mods.cmd`).
- `TextArea` also gets `replace_ranges` (D1). These three builder methods are its only change; other text boxes do not
  use them.

### D5. Key names come from a function of the platform

`fn stress_keys(platform) -> (click, shortcut)` returns `("Ctrl+click", "Ctrl+'")` or `("Cmd+click", "Cmd+'")`.
`UNDO_KEYS` and `REDO_KEYS` stay as they are. The UI passes the platform it runs on, and tests pass each of the three,
so the tooltip and **action line** scenarios for macOS run on Linux CI too. The tooltip names the US key `'`. On a
non-US physical layout that key carries another character (Ä on German), so the name is wrong there (see Risks).

### D6. Patch 7 in the vendored Rune: double-click selects the whole word

In `runtime/selection/click.rs::unit_at`, the `Unit::Word` branch returns the replacement's range when the hit is on a
replacement. The patch skips that early return when the replacement's display text is one letter followed only by
combining marks and touches a letter on either side. Selection then falls through to the existing word selection over
the display text, which already treats `му́ка` as one word. The patched lines carry `PATCH` comments, and
`crates/desktop/vendor/README.md` gets a "Patch 7" section. The app uses no other replacements in text inputs today.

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
- `speak.stress_hint`, `speak.stress_exact` and `speak.model_holos` stay as they are. The 15 other locales get
  translations that keep the placeholders, and the existing test that every locale has every key covers them.

### D8. Acceptance tests in the fork: behave with a headless app driver

`acceptance-tests/` (fork only, `stack: python`) follows the spec-as-source layout: the extracted Gherkin, behave, and
an HTML report. Its steps reach the system three ways:

- **App scenarios** (`stress-display` editing and drawing, `stress-placement`, `stress-hint` captions): through a
  **headless app driver**. This is a small Rust program in `acceptance-tests/driver/`, outside the workspace, that
  compiles the desktop app's sources and runs the real view in `Runtime::with_text`, as the app's own UI tests do.
  - It reads JSON commands on stdin: set language, mode, platform and text; place the caret or selection by
    letters; press keys; click or stress-click a letter; press a button by its key; paste; copy; generate.
  - It answers with JSON observations: the **stored text**, the drawn text (`TextEdit::display`), the caret and
    selection, focus, the element tree (button shown or enabled, tooltip, label, captions), the clipboard, the saved
    `speak-text.txt`, and the text sent to the engine (a test engine client).
  - A step definition converts "the "у" of "мука"" into byte offsets with the same **word** rules.
- **Engine scenarios** (`A plus and an acute reach every model the same way`): import `normalize` from the engine and
  run it with each backend name.
- **Data scenarios** (locales; the **shared stress cases**): read the locale JSON files, and run the Rust and Python
  shared-case tests.

The keyboard-layout scenario sends the event a window produces for that layout (`Command('\'')`). The remap itself
is Rune's and is checked by hand on each system.

Alternatives:

- Driving the real app through Rune's `--inspect-socket`. Rejected for CI: it needs a window and a GPU (the server
  has none), and it is Unix only. It stays useful for a manual check on the Mac.
- A `#[cfg(test)]` bridge inside `crates/desktop`. It is the fallback if the out-of-workspace driver cannot compile
  the app's sources (first task). It would have to stay out of the upstream PR.

### D9. Engine test, no engine change

`engine/tests/test_stress_forms.py` checks, for `uk`, `ru` and `be` and each backend name `normalize` knows (`None`,
`omnivoice`, `chatterbox`, `zonos`, `holos` and the others in `backends/`), that `+` and U+0301 give the same text. A
second test reads `engine/tests/stress_cases.json` through `take_marks`. Neither changes engine code.

## Risks / Trade-offs

- [Sentence starts can differ between the text box and the engine's prepared text (numbers spelled out, long text cut
  into pieces)] → The action treats a name's capital as the stress only at a sentence start in the text box. The
  shared cases pin the text-box rule, and the gap is documented as accepted.
- [Patch 7 may be refused upstream or conflict with a Rune bump] → It is a few lines in one function, marked
  `PATCH`, with its own README section. Without it, double-click on a stressed vowel selects that vowel only, and
  nothing else breaks.
- [Word motion stops at a stressed vowel] → The user accepted this as no worse than today's `+`. The specs say so.
- [Tooltip key name on non-US keyboards (Ä on German)] → It is named as the US `'`, like other apps' Ctrl+'
  shortcuts. Revisit if users report it.
- [Fonts: U+0301 over a capital Cyrillic vowel could clip at the editor's 25 px line height] → The app bundles Noto
  Sans on every OS, so a screenshot check of `за́мок`, `ЗА́МОК` and `а̀втомо̀того́нщих` in each locale covers it.
- [Screen readers read the drawn text (`му́ка`)] → That is the intended reading. The result of an action is not
  announced, which is an open question for the owner.
- [The headless driver must compile the app's sources outside the workspace] → A spike comes first. The fallback is
  the `#[cfg(test)]` bridge (D8), and the `--inspect-socket` check on the Mac stays manual.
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
- Final wording of the four English texts (D7), and whether the owner wants an announcement after an action.
- Whether the owner accepts Patch 7, or prefers to leave double-click as Rune does it.
- No in-force ADR needs revisiting; none exist yet.
