## Why

The standard Russian, Ukrainian and Belarusian keyboard layouts have no key for the acute accent, so Speak users mark
stress by typing `+` before the vowel and then read a text full of pluses (`м+ука`). Speak should show stress the way
people write it (`му́ка`) and let the user set, move or remove a **word**'s stress with one action on its vowel.

## What Changes

- Drawn accents. In Speak's text box, when Style → Language is a **stress language**, each `+` that the engine reads
  as a **stress mark** is shown as a **drawn accent**: `м+ука` shows as `му́ка`. The **stored text** keeps the `+`, so
  Copy, `speak-text.txt` and the engine get exactly what they get today. Everything else shows as typed: a `+` the
  engine does not read as a mark (`a+b`), every `+` in other languages, a capital vowel (`замОк`), and a typed or
  pasted acute, which is real text.
- A new а́ button in the head of Speak's text box, beside Undo, Redo, Clear, Open and Marks, shown only for a
  **stress language**. Pressing it performs the **Stress action** on the **target vowel**: a selection of exactly one
  vowel, else the vowel just after the caret, else the one just before it in the same **word**. With no **target
  vowel** the button is greyed out. The text box keeps its caret and selection. The button has a tooltip that names
  its shortcut, as Undo's does, and a screen-reader label.
- Ctrl+' (Cmd+' on macOS) does what the button does while the text box has the keyboard focus. It is matched by
  where the key sits, the apostrophe key of a US keyboard (Э on Russian and Belarusian layouts, Є on Ukrainian),
  whatever character the layout gives it. Ctrl+click (Cmd+click on macOS) on a vowel performs
  the **Stress action** on that vowel in one step and keeps the caret and selection. With no **target vowel**, or in
  another language, the shortcut does nothing and a modified click is an ordinary click.
- One **main stress** per **word**:
  - On a vowel without a **stress mark**, the action removes the **word**'s other **stress marks** and puts a `+`
    before this vowel (shown `за́мок`). A capital that the engine reads as the stress counts as a **stress mark**
    and is lowercased when it goes.
  - On a vowel with a **stress mark**, only that mark goes (`Фено́ме́н` → `Феноме́н`). A capital that the engine
    ignored only because of the removed mark is lowercased too, so removing a mark never moves the stress.
  - **Secondary stress marks** (graves) are never touched, except one on the **target vowel**, which the stress
    replaces. Hyphenated parts (`пла̀щ‑пала́тка`) are separate **words**.
  - A vowel from which the engine would read no stress after a `+` is never a **target vowel**: a vowel right after
    a digit or Latin letter (the `у` of `2угол`, while its `о` can take one: `2уг+ол`), or the only letter of a
    one-letter **word** written as a capital (`О`). The engine reads the stress of `2уг+ол` but loses it when it
    spells out the number (`дваугол`), so no model hears it yet: a known engine gap, outside this change.
  - Which `+`, acute and capital count follows the engine's own rule, applied to the text box's text: a name such as
    `МінОборони` keeps its capital mid-sentence, and capitals in an all-caps **word** are never **stress marks**.
- Editing works as with any accented letter. One **Stress action** is one undo step. Backspace after a vowel with a
  **drawn accent** (or Delete before it) removes the vowel with its mark, so no stray `+` is left. The caret steps
  over a stressed vowel in one move, double-click selects the whole **word**, and word-by-word motion stops at a
  stressed vowel, as it stops at a typed `+` today. A `+` typed before a vowel is drawn at once wherever the engine
  reads it as a stress.
- Every model: the action works the same with each one, HolosTTS (Exact Ukrainian stress) included, and what the engine
  hears does not change.
- Texts:
  - The **stress hint** (`speak.stress_hint`, `speak.stress_exact`) stays as it is, in Text and in Book. It now also
    shows for Belarusian, with a Belarusian example (`з+амак`).
  - In Text mode, a new **action line** follows the **stress hint** and names Ctrl/Cmd+click and Ctrl/Cmd+'. It is one
    new text with placeholders for the keys.
  - The guide under **Marks** (`speak.guide_stress_text`, `speak.guide_stress_exact`) names the action.
  - The button gets a tooltip and a label. Each new or changed text is in all 16 locales.
- Not in this change: automatic stress placement; re-speaking one **word**; engine changes; reading **secondary stress
  marks**; Edit's line editors, which keep showing `+` as typed; Book text, which is imported, not edited; languages
  other than the **stress languages**.
- No breaking change: the **stored text**, the API, the MCP server and what each model gets stay the same.

## Capabilities

### New Capabilities

- `stress-display`: how Speak's text box shows **stress marks** for a **stress language** (which marks become **drawn
  accents** and which stay as typed); what the **stored text**, Copy, `speak-text.txt` and the engine get; editing
  around a **drawn accent**; and the shared rule by which the app reads marks as the engine does, with test cases both
  sides run and an engine test that `+` and an acute give the same text for every backend.
- `stress-placement`: the **Stress action** by the а́ button, Ctrl/Cmd+' and Ctrl/Cmd+click: when the button shows and
  is enabled, how the **target vowel** is found, one **main stress** per **word** (adding, moving and removing marks,
  capitals, **secondary stress marks**), undo, focus, caret and selection, and accessibility.
- `stress-hint`: the captions and guide that teach stress: the **stress hint** for Ukrainian, Russian and Belarusian in
  Text and in Book, with and without HolosTTS; the **action line** in Text mode; and the **Marks** guide.

### Modified Capabilities

- None: `openspec/specs/` is empty. The stress hint (#417) and the engine's mark handling (#420, #453, #466) have no
  specs yet.

## Impact

- App (Rust): `crates/desktop/src/ui/speak.rs` (text panel head and button, the text box, `language_row`, tests and
  screenshot scenes), `crates/desktop/src/ui/components.rs` (`TextArea` passes the new handlers through),
  `crates/desktop/src/ui/marks.rs` (the guide) and a new icon. The engine's mark-reading rule (what `take_marks` and
  `_read` in `backends/omnivoice_stress.py` apply, graves stripped first), with the steps that prepare the text before
  it (trim, pieces, NFC, phoneme groups), is mirrored in Rust and checked against shared test cases.
- UI toolkit: the accents are drawn as **display replacements** of Rune's editor. Rune treats each one as its own
  unit, so double-click on a stressed vowel needs a small **toolkit patch** in the vendored Rune, listed in
  `crates/desktop/vendor/README.md`; word-by-word motion is left as Rune does it. Rune's `on_input_press` already gives
  the modifiers and the glyph under a click.
- Keyboard: Ctrl+' and Cmd+' are free in Rune's editor and the app. Rune tells a key handler where the key sits, so
  the app matches the apostrophe key itself; no patch is needed. That matters on macOS, where Rune does not turn ⌘+Э
  into ⌘+'. It still has to be checked on each system. On some non-US keyboards that key is not `'` (Ä on German), so
  the tooltip's key name is only right for US-style keyboards.
- Fonts: U+0301 must sit over Cyrillic vowels, capitals included, in the app's font on Windows, macOS and Linux.
- Accessibility: what a screen reader reads for a **drawn accent**, and whether the result of an action is announced,
  are for design.
- Engine (Python): no behaviour change; one new test. It already reads `+` and U+0301 in `uk`, `ru` and `be`
  (`take_marks`; `holos_worker.py` for HolosTTS). The API and the MCP server never see the text box.
- Texts and docs: the **action line**, the two guide texts, the button's tooltip and label in the 16 files of
  `crates/desktop/locales/`; `docs/usage.md` ("Word stress (Ukrainian)" and its hint paragraph, and the list of the
  text box's head buttons); a line in `CHANGELOG.md` and in each of the 15 `docs/changelog/CHANGELOG_<XX>.md`.
- Upstream process: tarpetos decides on the interface. First an issue with an English mockup (only the edited Russian
  text stays Russian), brought in line with these decisions, and their agreement; then a PR from `upstream/master` with
  screenshots in its first comment. `openspec/`, `glossary/`, `adr/`, `docs/superpowers/` and the agent folders stay
  in the fork.
