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
- [ ] 1.13 Code review of group 1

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
- [ ] 2.4 Record the owner's answer in `docs/superpowers/README.md`. If it changes texts or behaviour, update this change's artifacts (openspec-update-change) before the affected tasks below. The upstream PR (group 13) waits for agreement

## 3. Mark reading in the app, pinned to the engine (ADR 0003, design D2, D9)

- [ ] 3.1 stress-display: `Given the shared stress cases, which include` — [senior-qa] red: the step loads `engine/tests/stress_cases.json` and matches each row of the table by its kind, checking that the case's text contains the example, and for the leading-spaces row that the text is exactly 21 spaces followed by the example; it fails because the file is missing → [senior-dev] green: add the file with the table's kinds and more, decomposed letters included, each case with its text as typed and its HolosTTS text. Add `engine/tests/test_stress_cases.py`, which trims each text as Generate does, cuts it with `_pieces` when long, takes each piece through the steps `_normalize` takes before `take_marks` and checks the words and stressed vowels; it then compares `normalize(text.strip(), lang, backend="holos")` with the case's HolosTTS text (`дваугол` for `2уг+ол`) → commit
- [ ] 3.2 stress-display: `When the app and the engine each read every case` — [senior-qa] red: run the Python and Rust shared-case tests and keep both results with their counts; the Rust test does not exist → [senior-dev] green: new `crates/desktop/src/ui/stress.rs` with `applies`, `words` and `stressed`, unit-tested first. Its test reads the cases with `include_str!`, passes each text as typed and fails on zero cases → commit
- [ ] 3.3 stress-display: `Then both find the same words and the same stressed vowels in every case` — [senior-qa] red: both tests pass and each has checked every case; the driver's manifest gains `unicode-normalization` and the `stress` module as the desktop crate does → [senior-dev] green: cover the rest of the rule and its preparation (design D2, ADR 0003). That means, in the engine's order, Generate's trim, `_pieces`, NFC by segments split where NFC never joins (`unicode-normalization`), skipping U+E000, phoneme groups as one sign, then the 20-character look-back, with unit tests for the byte mapping (in `он+аK.` with the Kelvin sign, `а` keeps its own bytes; е with a combining diaeresis and acute gives `ё` over the first two characters and the acute with its own bytes), capitals in mid-sentence and at a sentence start, all-caps words, `+О`, a `+` or acute winning over a capital, graves, the spacing acute, apostrophes, and `‑` (U+2011) between words → commit
- [ ] 3.4 stress-display: `Given the text's language is <…>` — [senior-qa] define it (no app code)
- [ ] 3.5 stress-display: `When the engine prepares "…" and "…" for each speech model` — [senior-qa] call the engine's `normalize` with every backend name it knows → [senior-dev] add `engine/tests/test_stress_forms.py` (design D9) with no engine change → commit
- [ ] 3.6 stress-display: `Then each speech model gets the same text for both` — [senior-qa] expected green at once, since the engine already does this. If it fails, stop and ask the user, because it would mean an engine change outside this change
- [ ] 3.7 Code review of group 3

## 4. Drawn accents and the stored text (stress-display, design D1)

- [ ] 4.1 `Given the Speak language is <…>` (also `Russian`, `Ukrainian`, `English`) — [senior-qa] one definition; the driver sets the language
- [ ] 4.2 `Given the text box holds "…"` — [senior-qa] the driver sets the text
- [ ] 4.3 `Given the text box is empty` — [senior-qa]
- [ ] 4.4 stress-display: `Then the text box shows "…"` — [senior-qa] red: the drawn text is still `м+ука` → [senior-dev] green: `stress::drawn(text, lang)` with ranges over the `+`, the vowel and every mark after it, unit-tested first (in `он+аK.` with the Kelvin sign the range covers only `+а`, so Delete before `а́` leaves `онK.`); `TextArea::replace_ranges`; the Speak text box passes `drawn` for a stress language only → commit
- [ ] 4.5 stress-display: Rule `Other text is drawn as typed` — [senior-qa] check its rows (`2+угол`, `a+b`, `замОк`, `му́ка`, `+О`, `м+ѝр`, English) red or green for the right reason → [senior-dev] green → commit
- [ ] 4.6 stress-display: `When the user changes the Speak language to English` — [senior-qa] red or green → [senior-dev] if red, redraw when the language changes → commit
- [ ] 4.7 `When the user pastes "…"` — [senior-qa]
- [ ] 4.8 `Then the stored text is "…"` — [senior-qa]
- [ ] 4.9 stress-display: `When the user selects all the text and copies it` — [senior-qa] with the driver's own clipboard
- [ ] 4.10 stress-display: `Then the clipboard holds "…"` — [senior-qa] expected green, because Copy takes the stored bytes
- [ ] 4.11 stress-display: `When the user generates speech` — [senior-qa]
- [ ] 4.12 stress-display: `Then the engine is asked to speak "…"` — [senior-qa] the fake engine's record; expected green
- [ ] 4.13 `When the user types "…"` — [senior-qa]
- [ ] 4.14 stress-display: `Then speak-text.txt holds "…"` — [senior-qa] read it after a first settle, a later edit and a bounded wait for the background write, in the driver's own data folder; expected green
- [ ] 4.15 [senior-dev] Timing unit test: `drawn` on a 20,000-character marked text stays within one frame's budget → commit
- [ ] 4.16 Code review of group 4

## 5. Editing a drawn accent (stress-display, design D1, D6)

- [ ] 5.1 `Given the caret is just before the "…" of "…"` — [senior-qa]
- [ ] 5.2 `Given the caret is just after the "…" of "…"` — [senior-qa]
- [ ] 5.3 stress-display: `Then the caret ends up just before the "…" of "…"` — [senior-qa] red or green, since Rune's own key handling may already move the caret → [senior-dev] if red, `stress::snap` (see 5.5) → commit
- [ ] 5.4 stress-display: `Given the speech model reads the mark "…"` — [senior-qa] the fake engine's model, selected and listing Russian, reads that mark, so its item in Marks is enabled
- [ ] 5.5 stress-display: `When the user inserts the mark "…" from Marks` — [senior-qa] the driver opens Marks and presses that enabled item; red: the stored text is `м+ [laugh] ука` → [senior-dev] green: `stress::snap` in `speak::settle`, outside the scripted check, gives `м [laugh] +ука` → commit. If 5.3 already landed `stress::snap`, this step is expected green and its run is recorded
- [ ] 5.6 stress-display: `When the user presses Backspace` — [senior-qa] expected green
- [ ] 5.7 stress-display: `When the user presses Delete` — [senior-qa] rows `м+ука`, `м+у̀ка`, `м+у´ка` expected green after 4.4
- [ ] 5.8 stress-display: `When the user moves the caret one character right` — [senior-qa] expected green
- [ ] 5.9 stress-display: `Then the caret ends up just after the "…" of "…"` — [senior-qa]
- [ ] 5.10 stress-display: `When the user double-clicks the "…" of "…"` — [senior-qa]
- [ ] 5.11 stress-display: `Then the selection is the word "…"` — [senior-qa] red: only `у́`, `є́`, `я́` or `а́` is selected → [senior-dev] green: Patch 7 in vendored `runtime/selection/click.rs::unit_at` with `PATCH` comments, finding the neighbouring letter across combining marks, apostrophes and U+E000, and selecting across U+E000. Its regression tests for `му́ка`, `Він п’є́.`, `Это мо̀я́.` and `Это он\uE000а́.` (a literal U+E000), plus a negative one, `он+а\uE000X.`, where the selection is only `он+а` in stored bytes, go in `crates/desktop`, and a "Patch 7" section goes in `crates/desktop/vendor/README.md` → commit
- [ ] 5.12 stress-display: `When the user moves the caret one word right` — [senior-qa] expected green, landing just after `у́`; if not, stop and ask, because rune-edit stays unpatched (design D6)
- [ ] 5.13 Code review of group 5

## 6. The stress button (stress-placement, design D3, D4)

- [ ] 6.1 stress-placement: `Then the stress button is <…>` — [senior-qa] red: no such element → [senior-dev] green: `icons::STRESS` (`stroke_icon!`); the `speak-stress` button between the Clear/Open group and Marks, shown when `applies(language)`; the platform value in the app's state with `stress_keys` (design D5); `speak.stress_button` in all 16 locales → commit
- [ ] 6.2 `Given exact Ukrainian stress is on` — [senior-qa]
- [ ] 6.3 `Given the caret is just before the last "…" of "…"` — [senior-qa]
- [ ] 6.4 `Given the caret is at the end of the text` — [senior-qa]
- [ ] 6.5 `Given the "…" of "…" is selected` — [senior-qa]
- [ ] 6.6 stress-placement: `When the user presses the stress button` — [senior-qa] red: the stored text does not change → [senior-dev] green: `stress::target` and `stress::action`, unit-tested first (the vowel after the caret, else before it; a selection of one vowel with its marks; any other selection gives none). The handler applies the edit and restores the selection inside one `undo_group`, and sets `focused = true` → commit
- [ ] 6.7 stress-placement: `Then the stress button is greyed out` — [senior-qa] red → [senior-dev] green: `stress::eligible`, unit-tested first (`2угол`: `у` no, `о` yes; `О`), and the button is enabled only when `target(...)` gives an eligible vowel → commit
- [ ] 6.8 stress-placement: Scenario `A later vowel after a digit can take a stress` — [senior-qa] check it is green for the right reason (`2уг+ол`)
- [ ] 6.9 stress-placement: `Then the selection is the "…" of "…"` — [senior-qa] red if the caret or selection moves → [senior-dev] green → commit
- [ ] 6.10 stress-placement: `When the user reaches the stress button with Tab and presses Space` — [senior-qa] red or green → [senior-dev] if red, the enabled button is in the Tab order and Space presses it → commit
- [ ] 6.11 stress-placement: `Then the text box has the keyboard focus` — [senior-qa]
- [ ] 6.12 Code review of group 6

## 7. The stress shortcut and the stress-click (stress-placement, design D4)

- [ ] 7.1 `Given the app runs on <…>` (also `Windows`) — [senior-qa] the driver sets the platform value
- [ ] 7.2 stress-placement: `Given the keyboard layout is <…>` (also `French`) — [senior-qa] uses the table of 1.10
- [ ] 7.3 stress-placement: `When the user presses the stress shortcut` — [senior-qa] the driver sends the physical press `Quote` with the primary modifier, with the layout's logical event or none (`Runtime::key_with`, `Runtime::physical_input`); red → [senior-dev] green: `TextArea::on_physical` wired to `El::on_physical_input`. It takes a `Quote` press with the primary modifier and no Shift or Alt, does nothing while composing, and returns `true` even with no target vowel. `TextArea::on_key` takes `Command('\'')` only when there is no physical key. Unit tests cover the macOS events (`Command('э')`, `Command('є')`), a physical press alone, and composition → commit
- [ ] 7.4 stress-placement: `When the user presses Ctrl with the key that types "…" on that layout` — [senior-qa] French `Digit4` with `Command('\'')`; expected green after 7.3
- [ ] 7.5 `Given the keyboard focus is outside the text box` — [senior-qa]
- [ ] 7.6 stress-placement: Scenarios `The shortcut needs the text box's focus`, `The shortcut does nothing in another language` and `The shortcut keeps the selection on the same letters` — [senior-qa] check each red or green for the right reason → [senior-dev] fixes any red → commit
- [ ] 7.7 stress-placement: `When the user stress-clicks the "…" of "…"` (and `the <…> of`, with "first" and "fourth vowel") — [senior-qa] the driver presses with the platform's primary modifier; red → [senior-dev] green: `stress::target_at`, unit-tested first (a vowel, or a `+` whose vowel is eligible), and `TextArea::on_press` wired to `on_input_press`. It acts on a single click when `target_at` gives an eligible vowel, claims the press and sets `focused = true`; otherwise it returns `false` → commit
- [ ] 7.8 stress-placement: `Then the caret ends up at the end of the text` — [senior-qa]
- [ ] 7.9 `When the user clicks the "…" of "…"` — [senior-qa]
- [ ] 7.10 stress-placement: `Then the caret ends up next to the "…" of "…"` — [senior-qa]
- [ ] 7.11 stress-placement: Scenario Outline `A stress-click that is an ordinary click` — [senior-qa] rows `м`, English and the `у` of `2угол`, red or green → [senior-dev] green → commit
- [ ] 7.12 stress-placement: Scenarios `A stress-click keeps the caret where it was` (focus from outside) and `A stress-click keeps a selection elsewhere` — [senior-qa] red or green → [senior-dev] green → commit
- [ ] 7.13 Code review of group 7

## 8. The rules of the Stress action (stress-placement, design D2, D3)

- [ ] 8.1 stress-placement: Rule `A word keeps one main stress` — [senior-qa] record the rows already green after 6.6 and 7.7, and prove the rest red for the right reason → [senior-dev] green: every other main stress mark in the word is removed and graves elsewhere are kept → commit
- [ ] 8.2 stress-placement: Rule `Acting on a stressed vowel removes its mark` — [senior-qa] record the rows already green after 6.6 and 7.7, and prove the rest red for the right reason → [senior-dev] green, including a capital that the removed mark was hiding → commit
- [ ] 8.3 stress-placement: Rule `Capitals count only where the engine reads them` — [senior-qa] record the rows already green after 6.6 and 7.7, and prove the rest red for the right reason → [senior-dev] green → commit
- [ ] 8.4 stress-placement: Rule `Without a target vowel nothing changes` — [senior-qa] all rows (`взгляд`, `му`, `2угол`, `О`) and the shortcut scenario green for the right reason
- [ ] 8.5 stress-placement: `When the user undoes once` — [senior-qa] expected green from `undo_group`
- [ ] 8.6 stress-placement: `When the user redoes once` — [senior-qa] the scenario `Redo keeps the caret where it was` is red if the selection is restored outside the undo group → [senior-dev] green → commit
- [ ] 8.7 Code review of group 8

## 9. Finding and naming the stress button (stress-placement, design D5)

- [ ] 9.1 stress-placement: `When the user points at the stress button` — [senior-qa]
- [ ] 9.2 stress-placement: `Then its tooltip names "…"` — [senior-qa] rows for Windows, Linux and macOS red or green → [senior-dev] green through the platform value → commit
- [ ] 9.3 stress-placement: `When a screen reader reads the text box head` — [senior-qa]
- [ ] 9.4 stress-placement: `Then it names the stress button` — [senior-qa] the label in the element tree; expected green, since `icon_button_if` uses one text for both
- [ ] 9.5 Code review of group 9

## 10. Captions, guide and locales (stress-hint, design D7)

- [ ] 10.1 `Given the app's language is English` — [senior-qa]
- [ ] 10.2 `Given Speak is in <…> mode` (also `Text mode`) — [senior-qa]
- [ ] 10.3 stress-hint: `Then the stress hint reads "…"` — [senior-qa] red for Belarusian → [senior-dev] green: `be` joins the Russian branch of `language_row` with `з+амак` → commit
- [ ] 10.4 stress-hint: `Then no stress hint is shown` — [senior-qa]
- [ ] 10.5 stress-hint: `Then the action line names "…" and "…"` — [senior-qa] red → [senior-dev] green: `speak.stress_action` through `tf`, in all 16 locales, in Text mode for a stress language, after the hint or `speak.stress_exact` → commit
- [ ] 10.6 stress-hint: `Then the action line is shown` — [senior-qa]
- [ ] 10.7 stress-hint: `Then no action line is shown` — [senior-qa]
- [ ] 10.8 stress-hint: `When the user opens the guide under Marks` — [senior-qa]
- [ ] 10.9 stress-hint: `Then its Word stress section names "…", a capital vowel, the acute accent, "…" and "…"` — [senior-qa] red → [senior-dev] green: `speak.guide_stress_text` and `speak.guide_stress_exact` move to `tf` with `{click}` and `{keys}`, changed in all 16 locales together → commit
- [ ] 10.10 stress-hint: `Then its line on Exact Ukrainian stress names "…"` — [senior-qa]
- [ ] 10.11 stress-hint: `Given the 16 locales of the app` — [senior-qa]
- [ ] 10.12 stress-hint: `When the stress texts of each locale are checked` — [senior-qa]
- [ ] 10.13 stress-hint: `Then every locale has each stress text with the English text's placeholders` — [senior-qa] expected green, since each key arrived with its translations
- [ ] 10.14 Code review of group 10

## 11. Documentation

- [ ] 11.1 [senior-dev] `docs/usage.md`, "Word stress (Ukrainian)": add the Stress button, shortcut and stress-click, the drawn accents and Belarusian. Keep "in both Text and Book" true for the marks, and say the action line is Text only. If `docs/architecture.md` lists the desktop's UI modules, add `stress.rs` and the shared cases → commit
- [ ] 11.2 [senior-dev] `CHANGELOG.md` and the 15 files in `docs/changelog/`, in the style of #466 → commit
- [ ] 11.3 Code review of group 11

## 12. Checks by hand

- [ ] 12.1 Go through CONTRIBUTING "Licence matters at each release" and confirm that nothing in it is touched: models, Commercial mode, the mark, prices and what the app sends all stay as they are. Note the new direct dependency `unicode-normalization` (MIT or Apache-2.0), already in `Cargo.lock`
- [ ] 12.2 Ask the user to check by hand on macOS:
  - ⌘-click, and ⌘+' on the US, Russian, Ukrainian and Belarusian layouts;
  - Ctrl+click still opens the context menu;
  - the shortcut does nothing while an input method is composing;
  - accents in `за́мок`, `ЗА́МОК` and `а̀втомо̀того́нщих` are not clipped;
  - optionally, the `--inspect-socket` check
- [ ] 12.3 Check by hand on Linux, or ask the user for Windows:
  - Ctrl+click, Ctrl+' and Ctrl+Э or Ctrl+Є;
  - on Windows' US-International layout, Ctrl+' sets the stress and the next letter typed comes out plain;
  - Cut of a stressed word gives the `+`;
  - a click in mixed right-to-left and Cyrillic text;
  - the same accent screenshot.

  Save the screenshots in `docs/superpowers/screenshots/`

## 13. Completion

- [ ] 13.1 Run the full suite: every scenario passes, zero pending or undefined steps, HTML report written
- [ ] 13.2 Run CONTRIBUTING "Checks": ruff format and check, `cargo fmt --all --check`, `cargo clippy --workspace --all-targets -- -D warnings`, `cargo test --workspace`, `uv run --group test pytest`
- [ ] 13.3 Code review of the whole change in a new Codex worker; send findings to their owners and run the tests again
- [ ] 13.4 Run `openspec validate add-click-to-stress --type change --strict` before archive. OpenSpec 2.4.1 warns about each fenced-Gherkin `Scenario:` (it wants WHEN and THEN outside the fence), so agree with the user how to handle those warnings
- [ ] 13.5 After the owner agrees (2.4): branch from `upstream/master` and pick only the code commits. Done when `git diff --stat upstream/master...HEAD` shows no fork-only path (`openspec/`, `acceptance-tests/`, `adr/`, `glossary/`, `docs/superpowers/`, agent folders). Write short PR text with the screenshots in the first comment. Ask the user before pushing or opening the PR
- [ ] 13.6 Update `docs/superpowers/README.md` with the state of the change, the issue and the PR
