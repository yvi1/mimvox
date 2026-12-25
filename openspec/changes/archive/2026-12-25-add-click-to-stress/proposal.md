## Why

The standard Russian, Ukrainian and Belarusian keyboard layouts have no key for the acute accent, so Speak users mark
stress by typing `+` before the vowel and then read a text full of pluses (`м+ука`). Speak should show stress the way
people write it (`му́ка`): the user sets, moves or removes a **word**'s stress with one action on its vowel.

## What Changes

The owner's answer on https://github.com/tarpetos/mimvox/issues/488 (2026-12-22) sets the design: a real accent in the
text, shown for Ukrainian, Russian and Belarusian only, no Rune patch, and no Ctrl+click for now.

- A new а́ button in the head of Speak's text box, beside Undo, Redo, Clear, Open and Marks, shown only for a
  **stress language**. Pressing it performs the **Stress action** on the **target vowel**: a selection of exactly one
  vowel, else the vowel just after the caret, else the one just before it in the same **word**. With no **target
  vowel** the button is greyed out. The text box keeps its caret and selection. The button has a tooltip that names
  its shortcut, as Undo's does, and a screen-reader label.
- Ctrl+' (Cmd+' on macOS) does what the button does while the text box has the keyboard focus. It is matched by
  where the key sits, the apostrophe key of a US keyboard (Э on Russian and Belarusian layouts, Є on Ukrainian),
  whatever character the layout gives it. With no **target vowel**, or in another language, it does nothing.
- One **main stress** per **word**:
  - On a vowel without an accent, the action puts a **stress accent**, a real U+0301, after it and removes the
    **word**'s other **stress marks**. A typed `+` on that vowel is replaced by the accent. A capital that the engine
    reads as the stress counts as a **stress mark** and is lowercased when it goes.
  - On a vowel with an accent or such a capital, only that mark goes (`Фено́ме́н` → `Феноме́н`). A capital that the
    engine ignored only because of the removed mark is lowercased too, so removing a mark never moves the stress.
  - **Secondary stress marks** (graves) are never touched, except one on the **target vowel**, which the stress
    replaces. Hyphenated parts (`пла̀щ‑пала́тка`) are separate **words**.
  - The only letter of a one-letter **word** written as a capital (`О`) is never a **target vowel**, as the engine
    reads no stress there. A vowel after a digit can be one (`2у́гол`). The engine reads that stress but loses it when
    it spells out the number (`дваугол`): a known engine gap, outside this change.
  - Which `+`, acute and capital count follows the engine's own rule, applied to the text box's text: a name such as
    `МінОборони` keeps its capital mid-sentence, and capitals in an all-caps **word** are never **stress marks**.
- The text holds what the box shows. A typed `+` stays a `+`. Copy, `speak-text.txt` and the engine get the text as
  it is. Editing around an accent works as it does for a typed or pasted one today. One **Stress action** is one undo
  step.
- Every model: the action works the same with each one, HolosTTS (Exact Ukrainian stress) included.
- Texts:
  - The **stress hint** (`speak.stress_hint`, `speak.stress_exact`) stays as it is, in Text and in Book. It now also
    shows for Belarusian, with a Belarusian example (`з+амак`).
  - In Text mode, a new **action line** follows the **stress hint** and names Ctrl/Cmd+'.
  - For a **stress language**, the guide under **Marks** adds one line that names the shortcut; its two lines stay.
  - The button gets a tooltip and a label. Each new or changed text is in all 16 locales.
- Not in this change: drawing a typed `+` as an accent; Ctrl/Cmd+click; a screen-reader announcement of the result;
  automatic stress placement; engine or Rune changes; reading **secondary stress marks**; Edit's line editors; Book
  text, which is imported, not edited; languages other than the **stress languages**.
- No breaking change: the API, the MCP server and what each model gets stay the same.

## Capabilities

### New Capabilities

- `stress-marks`: the **stress accent** as ordinary text, which the box shows, Copy, `speak-text.txt` and the engine
  get; and the shared rule by which the app reads marks as the engine does, with test cases both sides run and an
  engine test that `+` and an acute give the same text for every backend.
- `stress-placement`: the **Stress action** by the а́ button and Ctrl/Cmd+': when the button shows and is enabled, how
  the **target vowel** is found, one **main stress** per **word** (adding, moving and removing marks, capitals,
  **secondary stress marks**), undo, focus, caret and selection, and accessibility.
- `stress-hint`: the captions and guide that teach stress: the **stress hint** for Ukrainian, Russian and Belarusian in
  Text and in Book, with and without HolosTTS; the **action line** in Text mode; and the **Marks** guide.

### Modified Capabilities

- None: `openspec/specs/` is empty. The stress hint (#417) and the engine's mark handling (#420, #453, #466) have no
  specs yet.

## Impact

- App (Rust): `crates/desktop/src/ui/speak.rs` (text panel head and button, `language_row`, tests and screenshot
  scenes), `crates/desktop/src/ui/components.rs` (`TextArea` passes two key handlers through),
  `crates/desktop/src/ui/marks.rs` (the guide) and a new icon. The engine's mark-reading rule (what `take_marks` and
  `_read` in `backends/omnivoice_stress.py` apply, graves stripped first), with the steps that prepare the text before
  it (trim, pieces, NFC, phoneme groups), is mirrored in Rust and checked against shared test cases.
- Keyboard: Ctrl+' and Cmd+' are free in Rune's editor and the app. Rune tells a key handler where the key sits, so
  the app matches the apostrophe key itself; no patch is needed. That matters on macOS, where Rune does not turn ⌘+Э
  into ⌘+'. It still has to be checked on each system. On some non-US keyboards that key is not `'` (Ä on German), so
  the tooltip's key name is only right for US-style keyboards.
- Fonts: U+0301 must sit over Cyrillic vowels, capitals included, in the app's font on Windows, macOS and Linux.
- Engine (Python): no behaviour change; new tests only. It already reads `+` and U+0301 in `uk`, `ru` and `be`
  (`take_marks`; `holos_worker.py` for HolosTTS). The API and the MCP server never see the text box.
- Texts and docs: the **action line**, the guide's shortcut line, the button's tooltip and label in the 16 files of
  `crates/desktop/locales/`; `docs/usage.md` ("Word stress (Ukrainian)" and its hint paragraph, and the list of the
  text box's head buttons); a line in `CHANGELOG.md` and in each of the 15 `docs/changelog/CHANGELOG_<XX>.md`.
- Upstream process: the owner agreed in #488. The PR comes from `upstream/master` with screenshots in its first
  comment. `openspec/`, `glossary/`, `adr/`, `docs/superpowers/` and the agent folders stay in the fork.
