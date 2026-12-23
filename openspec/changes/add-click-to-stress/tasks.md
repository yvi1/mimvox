Roles: `[senior-qa]` writes the step definition and proves it red for the right reason. `[senior-dev]` makes it green,
test-first. Then commit. Code commits touch only upstream paths, so they can be picked onto a branch from
`upstream/master`. Commits to `acceptance-tests/` are separate from them. Each new or changed locale key lands in all
16 locales in the commit that first uses it (design D7). At the end of each group that has commits, the code review runs
as the apply guidance says. A step marked "expected green" still gets its run recorded. If it is red, its owner fixes
it in the same task.

## 1. First-time setup — skip this whole section if `acceptance-tests/` already exists

- [x] 1.1 Confirm the acceptance stack: `stack: python` is already in `openspec/config.yaml`, so nothing to add
- [x] 1.2 [senior-qa] Spike the headless app driver (ADR 0002, design D8). Build a Rust crate in `acceptance-tests/driver/` with its own empty `[workspace]`. It mirrors the crate-root modules, the `engine` alias, the assets and the direct dependencies of `crates/desktop/src/main.rs`, and the root manifest's patches (vendored Rune and winit), and it runs the Speak view in `Runtime::with_text`. From its first run it isolates itself: before `AppState` is built it sets `MIMVOX_DATA` to a new absolute temporary folder, and it calls `Runtime::use_clipboard` with its own `MemoryClipboard`. Done when one JSON command (`set_text`) on stdin gives the stored text back on stdout, and the user's data folder is untouched. If it cannot compile, record why in design.md Open Questions and switch to the `#[cfg(test)]` bridge, kept out of upstream PRs
- [x] 1.3 [senior-qa] Create `acceptance-tests/` at the repo root as an independent Python project (`behave>=1.2.7`, `behave-html-formatter`). Before the suite it builds the driver; for each scenario it starts one isolated driver process and stops it after
- [x] 1.4 [senior-qa] Copy the acceptance-test-authoring skill's `python` reference files verbatim into `acceptance-tests/`. See `references/python/SETUP.md` "Files to copy"; the destination filenames are load-bearing. The runner then extracts the Gherkin from every `spec.md` under `openspec/` into `acceptance-tests/.extracted/` and finds the extracted features, leaving out `openspec/changes/archive/`
- [x] 1.5 [senior-qa] Make the single test command always write an HTML report under `acceptance-tests/reports/`
- [x] 1.6 [senior-qa] Add the spec-lint command (extract, then `gherkin-lint .extracted`). Put `.extracted/`, `reports/` and `driver/target/` in `acceptance-tests/.gitignore`, never in the root `.gitignore`
- [x] 1.7 [senior-qa] Add the driver's fake engine: the app's real `engine-client` transport to a recording process based on `crates/desktop/examples/fake_engine.py`. It keeps the text of each `tts.generate`. Its speech model lists `ru`, `uk`, `be` and `en` and reads the mark `laugh`, and the driver selects it
- [x] 1.8 [senior-qa] Add the Python client for the driver's JSON protocol, with the commands and observations of design D8. The drawn text comes from `Runtime::text_fits()`, never from the state's `TextEdit::display()`
- [x] 1.9 [senior-qa] Add the letter locator, which turns "the "у" of "мука"" into byte offsets with the word rules of design D2. It also accepts "first", "last" and "fourth vowel", fragments spanning several engine words (`пла̀щ‑пала́тка`) and a digit prefix (`2угол`). Cover it with unit tests
- [x] 1.10 [senior-qa] Add the keyboard-layout table of design D8: for each platform and layout, the physical key `Quote` with the logical event the window sends, or no logical event (US-International on Windows)
- [x] 1.11 [senior-qa] Write `acceptance-tests/README.md`: how to run the suite and the lint, where the HTML report goes, how the driver is built and isolated, and that the folder is fork-only
- [x] 1.12 [senior-qa] Run `python run_acceptance.py --print-locations` and `--dry-run`. Done when all three features of this change are listed, nothing comes from `changes/archive/`, and every step is undefined
- [x] 1.13 Code review of group 1

## 2. Agreement with the owner, before any upstream PR

- [x] 2.1 Bring `docs/superpowers/demo/click-to-stress-shortcut-mockup.html` in line with the specs. That file is untracked; do not commit it:
  - the button, shortcut and stress-click keep the caret and selection on the same letters;
  - a word includes graves (U+0300);
  - capitals count by the engine's rule;
  - one main stress per word;
  - `+` is drawn as an accent, also with an acute or a grave after the vowel;
  - `2уг+ол` is allowed and the `у` of `2угол` is not;
  - Belarusian is included
- [x] 2.2 Make an English copy for the issue: English interface, Russian and Ukrainian only in the edited text. Keep the Russian copy for the user
- [x] 2.3 Draft a short issue for `tarpetos/mimvox`. It covers the Stress button, shortcut and stress-click, and the drawn accents. It proposes the four English texts of design D7 and asks two questions: Patch 7, and whether to announce an action. Ask the user to approve the text, and open the issue only after approval
- [x] 2.4 Record the owner's answer in `docs/superpowers/README.md`. It changed the behaviour (a real accent, no Rune patch, no Ctrl+click), so this change's artifacts were updated
- [x] 2.5 Bring both mockups in `docs/superpowers/demo/` in line with the new specs: the button and the shortcut write a real accent, a typed `+` shows as typed, no Ctrl/Cmd+click. Do not post them again unless the owner asks

## 3. Mark reading in the app, pinned to the engine (ADR 0003, design D2, D9)

- [x] 3.1 stress-marks: `Given the shared stress cases, which include` — [senior-qa] red: the step loads `engine/tests/stress_cases.json` and matches each row of the table by its kind, checking that the case's text contains the example, and for the leading-spaces row that the text is exactly 21 spaces followed by the example; it fails because the file is missing → [senior-dev] green: add the file with the table's kinds and more, decomposed letters included, each case with its text as typed and its HolosTTS text. Add `engine/tests/test_stress_cases.py`, which trims each text as Generate does, cuts it with `_pieces` when long, takes each piece through the steps `_normalize` takes before `take_marks` and checks the words and stressed vowels; it then compares `normalize(text.strip(), lang, backend="holos")` with the case's HolosTTS text (`дваугол` for `2уг+ол`) → commit
- [x] 3.2 stress-marks: `When the app and the engine each read every case` — [senior-qa] red: run the Python and Rust shared-case tests and keep both results with their counts; the Rust test does not exist (done, `aee98222`; the step runs `ui::stress::tests::shared_cases` and reads the line `shared stress cases checked: N`) → [senior-dev] green: new `crates/desktop/src/ui/stress.rs` with `applies`, `words` and `stressed`, unit-tested first. Its `shared_cases` test reads the cases with `include_str!`, passes each text as typed, prints the count and fails on zero cases; it does not compare yet (3.3 turns that on) → commit
- [x] 3.3 [senior-qa] first mirrors `unicode-normalization` in the driver's manifest → [senior-dev] `shared_cases` compares every case's words and stressed vowels, red first, then green: cover the rest of the rule and its preparation (design D2, ADR 0003). That means, in the engine's order, Generate's trim, `_pieces`, NFC by segments split where NFC never joins (`unicode-normalization`), skipping U+E000, phoneme groups as one sign, then the 20-character look-back, with unit tests for the byte mapping (in `он+аK.` with the Kelvin sign, `а` keeps its own bytes; е with a combining diaeresis and acute gives `ё` over the first two characters and the acute with its own bytes), capitals in mid-sentence and at a sentence start, all-caps words, `+О`, a `+` or acute winning over a capital, graves, the spacing acute, apostrophes, and `‑` (U+2011) between words → commit → stress-marks: `Then both find the same words and the same stressed vowels in every case` — [senior-qa] expected green
- [x] 3.4 stress-marks: `Given the text's language is <…>` — [senior-qa] define it (no app code)
- [x] 3.5 stress-marks: `When the engine prepares "…" and "…" for each speech model` — [senior-qa] call the engine's `normalize` with every backend name it knows → [senior-dev] add `engine/tests/test_stress_forms.py` (design D9) with no engine change → commit
- [x] 3.6 stress-marks: `Then each speech model gets the same text for both` — [senior-qa] expected green at once, since the engine already does this. If it fails, stop and ask the user, because it would mean an engine change outside this change
- [x] 3.7 Code review of group 3

## 4. The stress button (stress-marks, stress-placement, design D1, D3, D4)

- [x] 4.1 [senior-qa] Fit the harness to a text box that shows what it holds: the letter locator (`support/letters.py`) no longer maps a `+` to a drawn accent, and the README and unused stress-click helpers follow. Harness tests red first
- [x] 4.2 `Given the Speak language is <…>`, `Given the text box holds "…"`, `Then the text box shows "…"`, `Then the stored text is "…"` — [senior-qa]
- [x] 4.3 stress-placement: `Then the stress button is <…>` (define it for `shown` and `hidden` only, so it does not clash with `greyed out`) — [senior-qa] red: no such element → [senior-dev] green: `icons::STRESS` (`stroke_icon!`); the `speak-stress` button between the Clear/Open group and Marks, shown when `applies(language)`; the platform value in the app's state with `stress_keys` (design D5), wired to the driver's `set_platform` by senior-qa; `speak.stress_button` in all 16 locales → commit
- [x] 4.4 `Given exact Ukrainian stress is on`, `Given the caret is just before the … of "…"` (also `the last "о"`, `first "е"`, `fourth vowel`, `"+"`), `Given the caret is just after the "…" of "…"`, `Given the caret is at the end of the text`, `Given the "…" of "…" is selected` — [senior-qa]
- [x] 4.5 stress-placement: `When the user presses the stress button` — [senior-qa] red: the stored text does not change → [senior-dev] green: `stress::target` and `stress::action` for setting an accent, unit-tested first (the vowel after the caret, else before it; a `+` and marks count as part of their vowel; a selection of one vowel; any other selection gives none). The handler applies the edit and restores the selection inside one `undo_group`, and sets `focused = true` → commit
- [x] 4.6 stress-placement: `Then the stress button is greyed out` — [senior-qa] red → [senior-dev] green: the button is enabled only when `target(...)` gives a vowel; the lone capital `О` gives none, unit-tested first (`2угол`: `у` and `о` both yes) → commit
- [x] 4.7 stress-placement: `Then the selection is the "…" of "…"`, `Then the caret ends up just before/after the "…" of "…"` — [senior-qa] red if the caret or selection moves → [senior-dev] green → commit
- [x] 4.8 stress-marks: `When the user selects all the text and copies it`, `Then the clipboard holds "…"`, `When the user generates speech`, `Then the engine is asked to speak "…"`, `Then speak-text.txt holds "…"` — [senior-qa] with the driver's own clipboard, fake engine and data folder; expected green after 4.5
- [x] 4.9 stress-placement: `When the user reaches the stress button with Tab and presses Space`, `Then the text box has the keyboard focus` — [senior-qa] red or green → [senior-dev] if red, the enabled button is in the Tab order and Space presses it → commit
- [x] 4.10 Code review of group 4

## 5. The stress shortcut (stress-placement, design D4)

- [x] 5.1 `Given the app runs on <…>`, `Given the keyboard layout is <…>` — [senior-qa] the driver sets the platform value; the table of 1.10
- [x] 5.2 stress-placement: `When the user presses the stress shortcut` — [senior-qa] the driver sends the physical press `Quote` with the primary modifier, with the layout's logical event or none; red → [senior-dev] green: `TextArea::on_physical` wired to `El::on_physical_input`. It takes a `Quote` press with the primary modifier and no Shift or Alt, does nothing while composing, and returns `true` even with no target vowel. `TextArea::on_key` takes `Command('\'')` only when there is no physical key. Unit tests cover the macOS events (`Command('э')`, `Command('є')`), a physical press alone, and composition → commit
- [x] 5.3 stress-placement: `When the user presses Ctrl with the key that types "…" on that layout`, `Given the keyboard focus is outside the text box` — [senior-qa] French `Digit4` with `Command('\'')`; expected green after 5.2
- [x] 5.4 stress-placement: Scenarios `The shortcut needs the text box's focus`, `The shortcut does nothing in another language`, `The shortcut changes nothing without a target vowel` and `The shortcut keeps the selection on the same letters` — [senior-qa] check each red or green for the right reason → [senior-dev] fixes any red → commit
- [x] 5.5 Code review of group 5

## 6. The rules of the Stress action (stress-placement, design D2, D3)

- [x] 6.1 stress-placement: Rule `A word keeps one main stress` — [senior-qa] record the rows already green after 4.5, and prove the rest red for the right reason → [senior-dev] green: every other main stress mark in the word is removed and graves elsewhere are kept → commit
- [x] 6.2 stress-placement: Rule `Acting on a stressed vowel removes its mark` — [senior-qa] record the rows already green, and prove the rest red for the right reason → [senior-dev] green, including a capital that the removed mark was hiding → commit
- [x] 6.3 stress-placement: Rule `Capitals count only where the engine reads them` — [senior-qa] record the rows already green, and prove the rest red for the right reason → [senior-dev] green → commit
- [x] 6.4 stress-placement: Rule `Without a target vowel nothing changes` — [senior-qa] all rows (`взгляд`, `му`, `О`), `2угол` and the shortcut scenario green for the right reason
- [x] 6.5 stress-placement: `When the user undoes once`, `When the user redoes once` — [senior-qa] `Redo keeps the caret where it was` is red if the selection is restored outside the undo group → [senior-dev] green → commit
- [x] 6.6 Code review of group 6

## 7. Finding and naming the stress button (stress-placement, design D5)

- [x] 7.1 stress-placement: `When the user points at the stress button` — [senior-qa]
- [x] 7.2 stress-placement: `Then its tooltip names "…"` — [senior-qa] rows for Windows, Linux and macOS red or green → [senior-dev] green through the platform value → commit
- [x] 7.3 stress-placement: `When a screen reader reads the text box head`, `Then it names the stress button` — [senior-qa] the label in the element tree; expected green, since `icon_button_if` uses one text for both
- [x] 7.4 Code review of group 7

## 8. Captions, guide and locales (stress-hint, design D7)

- [x] 8.1 `Given the app's language is English` — [senior-qa]
- [x] 8.2 `Given Speak is in <…> mode` (also `Text mode`), `Given exact Ukrainian stress is off` — [senior-qa]
- [x] 8.3 stress-hint: `Then the stress hint reads "…"` — [senior-qa] red for Belarusian → [senior-dev] green: `be` joins the Russian branch of `language_row` with `з+амак` → commit
- [x] 8.4 stress-hint: `Then no stress hint is shown` — [senior-qa]
- [x] 8.5 stress-hint: `Then the action line names "…"` — [senior-qa] red → [senior-dev] green: `speak.stress_action` through `tf`, in all 16 locales, in Text mode for a stress language, after the hint or `speak.stress_exact`; [senior-qa] makes the harness test in `tests/test_app_driver.py` assert the two caption alternatives apart from the action line, and runs the harness pytest → commit
- [x] 8.6 stress-hint: `Then the action line is shown` — [senior-qa]
- [x] 8.7 stress-hint: `Then no action line is shown` — [senior-qa]
- [x] 8.8 stress-hint: `When the user opens the guide under Marks` — [senior-qa]
- [x] 8.9 stress-hint: `Then its Word stress section names "…", a capital vowel, the acute accent and "…"` — [senior-qa] red → [senior-dev] green: `speak.guide_stress_keys` through `tf`, shown only when `applies(language)`, in all 16 locales; the two existing lines stay → commit
- [x] 8.10 stress-hint: `Then its Word stress section does not name "…"` — [senior-qa] expected green if 8.9 gates the line; if red, [senior-dev] gates it
- [x] 8.11 stress-hint: `Given the 16 locales of the app` — [senior-qa]
- [x] 8.12 stress-hint: `When the stress texts of each locale are checked` — [senior-qa]
- [x] 8.13 stress-hint: `Then every locale has each stress text with the English text's placeholders` — [senior-qa] expected green, since each key arrived with its translations
- [x] 8.14 Code review of group 8

## 9. Documentation

- [x] 9.1 [senior-dev] `docs/usage.md`, "Word stress (Ukrainian)": add the Stress button and shortcut, and Belarusian. Keep "in both Text and Book" true for the marks, and say the action line is Text only. If `docs/architecture.md` lists the desktop's UI modules, add `stress.rs` and the shared cases → commit
- [x] 9.2 [senior-dev] `CHANGELOG.md` and the 15 files in `docs/changelog/`, in the style of #466 → commit
- [x] 9.3 Code review of group 9

## 10. Checks by hand

- [x] 10.1 Go through CONTRIBUTING "Licence matters at each release" and confirm that nothing in it is touched: models, Commercial mode, the mark, prices and what the app sends all stay as they are. Note the new direct dependencies `unicode-normalization` (MIT or Apache-2.0) and `unicode-general-category` (Apache-2.0), both already in `Cargo.lock`
- [x] 10.2 Ask the user to check by hand on macOS:
  - ⌘+' on the US, Russian, Ukrainian and Belarusian layouts;
  - the shortcut does nothing while an input method is composing;
  - holding the shortcut changes the accent once;
  - accents in `за́мок`, `ЗА́МОК` and `а̀втомо̀того́нщих` are not clipped;
  - optionally, the `--inspect-socket` check
- [ ] 10.3 Check by hand on Linux, and ask the user to check on Windows. Both are needed; a system not yet checked stays listed as pending in `docs/superpowers/README.md`:
  - Ctrl+' and Ctrl+Э or Ctrl+Є;
  - holding the shortcut changes the accent once;
  - on Windows' US-International layout, Ctrl+' sets the stress and the next letter typed comes out plain;
  - the same accent screenshot.

  Save the screenshots in `docs/superpowers/screenshots/`

## 11. Completion

- [x] 11.1 Run the full suite: every scenario passes, zero pending or undefined steps, HTML report written
- [x] 11.2 Run CONTRIBUTING "Checks": ruff format and check, `cargo fmt --all --check`, `cargo clippy --workspace --all-targets -- -D warnings`, `cargo test --workspace`, `uv run --group test pytest`
- [x] 11.3 Code review of the whole change in a new Codex worker; send findings to their owners and run the tests again
- [x] 11.4 Run `openspec validate add-click-to-stress --type change --strict` before archive. OpenSpec 2.4.1 warns about each fenced-Gherkin `Scenario:` (it wants WHEN and THEN outside the fence), so agree with the user how to handle those warnings. Run on 2026-12-23: warnings only (the fenced `Scenario:` blocks and two long requirements); the user accepted them as they are, without rewriting the specs
- [ ] 11.5 Branch from `upstream/master` and pick only the code commits. Done when `git diff --stat upstream/master...HEAD` shows no fork-only path (`openspec/`, `acceptance-tests/`, `adr/`, `glossary/`, `docs/superpowers/`, agent folders). Write short PR text with the screenshots in the first comment. Ask the user before pushing or opening the PR
- [ ] 11.6 Update `docs/superpowers/README.md` with the state of the change, the issue and the PR
