Roles: `[senior-qa]` writes the step definition and proves it red for the right reason. `[senior-dev]` makes it green,
test-first. Then commit. Code commits touch only upstream paths, so they can be picked onto a branch from
`upstream/master`. Commits to `acceptance-tests/` are separate from them. At the end of each group that has commits,
the code review runs as the apply guidance says.

## 1. First-time setup — skip this whole section if `acceptance-tests/` already exists

- [ ] 1.1 Confirm the acceptance stack: `stack: python` is already in `openspec/config.yaml`, so nothing to add
- [ ] 1.2 [senior-qa] Spike the headless app driver (ADR 0002, design D8). Build a Rust crate in `acceptance-tests/driver/` with its own empty `[workspace]`, so the root `Cargo.toml` stays unchanged. It compiles `crates/desktop` sources through `#[path]` modules, as `examples/engine_smoke.rs` does, and runs the Speak view in `Runtime::with_text`. Done when one JSON command (`set_text`) on stdin gives the stored text back on stdout. If it cannot compile, record why in design.md Open Questions and switch to the `#[cfg(test)]` bridge, kept out of upstream PRs
- [ ] 1.3 [senior-qa] Create `acceptance-tests/` at the repo root as an independent Python project (`behave>=1.2.7`, `behave-html-formatter`). Before the suite it builds the driver; for each scenario it starts one driver process and stops it after
- [ ] 1.4 [senior-qa] Copy the acceptance-test-authoring skill's `python` reference files verbatim into `acceptance-tests/`. See `references/python/SETUP.md` "Files to copy"; the destination filenames are load-bearing. The runner then extracts the Gherkin from every `spec.md` under `openspec/` into `acceptance-tests/.extracted/` and finds the extracted features, leaving out `openspec/changes/archive/`
- [ ] 1.5 [senior-qa] Make the single test command always write an HTML report under `acceptance-tests/reports/`
- [ ] 1.6 [senior-qa] Add the spec-lint command (extract, then `gherkin-lint .extracted`). Gitignore `acceptance-tests/.extracted/`, `acceptance-tests/reports/` and `acceptance-tests/driver/target/`
- [ ] 1.7 [senior-qa] Add the World helpers:
  - a Python client for the driver's JSON protocol (commands and observations as listed in design D8);
  - a letter locator for "the "у" of "мука"", "the last "о" of …", "first "е"" and "fourth vowel", which turns them into byte offsets with the word rules of design D2
- [ ] 1.8 [senior-qa] Write `acceptance-tests/README.md`: how to run the suite and the lint, where the HTML report goes, how the driver is built, and that the folder is fork-only
- [ ] 1.9 [senior-qa] Run `python run_acceptance.py --print-locations` and `--dry-run`. Done when all three features of this change are listed, nothing comes from `changes/archive/`, and every step is undefined
- [ ] 1.10 Code review of group 1

## 2. Agreement with the owner, before any upstream PR

- [ ] 2.1 Bring `docs/superpowers/demo/click-to-stress-shortcut-mockup.html` in line with the specs. That file is untracked; do not commit it:
  - the button and shortcut keep the caret and selection on the same letters;
  - a word includes graves (U+0300);
  - capitals count by the engine's rule;
  - one main stress per word;
  - `+` is drawn as an accent;
  - Belarusian is included
- [ ] 2.2 Make an English copy for the issue: English interface, Russian and Ukrainian only in the edited text. Keep the Russian copy for the user
- [ ] 2.3 Draft a short issue for `tarpetos/mimvox`. It covers the Stress button, shortcut and stress-click, and the drawn accents. It proposes the four English texts of design D7 and asks two questions: Patch 7, and whether to announce an action. Ask the user to approve the text, and open the issue only after approval
- [ ] 2.4 Record the owner's answer in `docs/superpowers/README.md`. If it changes texts or behaviour, update this change's artifacts (openspec-update-change) before the affected tasks below. The upstream PR (group 11) waits for agreement

## 3. Mark reading in the app, pinned to the engine (ADR 0001, design D2, D9)

- [ ] 3.1 stress-display: `Given the shared stress cases, which include` — [senior-qa] red: the step loads `engine/tests/stress_cases.json` and checks that every row of the table is in it; it fails because the file is missing → [senior-dev] green: add the file with the table's 15 kinds and more, and `engine/tests/test_stress_cases.py` reading it through `take_marks` → commit
- [ ] 3.2 stress-display: `When the app and the engine each read every case` — [senior-qa] red: run the Python and Rust shared-case tests and keep both results; the Rust test does not exist → [senior-dev] green: new `crates/desktop/src/ui/stress.rs` with `applies`, `words` and `stressed`, unit-tested first. Its test reads the cases with `include_str!` → commit
- [ ] 3.3 stress-display: `Then both find the same words and the same stressed vowels in every case` — [senior-qa] red: both tests pass and each has checked every case → [senior-dev] green: cover the rest of the rule: capitals in mid-sentence and at a sentence start, all-caps words, a `+` or acute winning over a capital, graves, the spacing acute, apostrophes, `‑` (U+2011) between words → commit
- [ ] 3.4 stress-display: `Given the text's language is <…>` — [senior-qa] define it (no app code)
- [ ] 3.5 stress-display: `When the engine prepares "…" and "…" for each speech model` — [senior-qa] call the engine's `normalize` with every backend name it knows → [senior-dev] add `engine/tests/test_stress_forms.py` (design D9) with no engine change → commit
- [ ] 3.6 stress-display: `Then each speech model gets the same text for both` — [senior-qa] expected to pass at once, since the engine already does this. If it fails, stop and ask the user, because it would mean an engine change outside this change
- [ ] 3.7 Code review of group 3

## 4. Drawn accents and the stored text (stress-display, design D1)

- [ ] 4.1 `Given the Speak language is <…>` (also `Russian`, `Ukrainian`, `English`) — [senior-qa] one definition; the driver sets the language
- [ ] 4.2 `Given the text box holds "…"` and `Given the text box is empty` — [senior-qa] driver sets the text
- [ ] 4.3 stress-display: `Then the text box shows "…"` — [senior-qa] red: the drawn text is still `м+ука` → [senior-dev] green: `stress::drawn(text, lang)`; `TextArea::replace_ranges`; the Speak text box passes `drawn` for a stress language only → commit
- [ ] 4.4 stress-display: Rule `Other text is drawn as typed` — [senior-qa] check that its rows (`2+угол`, `a+b`, `замОк`, `му́ка`, English) are red or green for the right reason → [senior-dev] green → commit
- [ ] 4.5 stress-display: `When the user changes the Speak language to English` — [senior-qa] red or green → [senior-dev] if red, redraw when the language changes → commit
- [ ] 4.6 `When the user types "…"`, `When the user pastes "…"` and `Then the stored text is "…"` — [senior-qa] driver input and the stored-text observation
- [ ] 4.7 stress-display: `When the user selects all the text and copies it` and `Then the clipboard holds "…"` — [senior-qa] red or green → [senior-dev] if Copy takes the drawn text, make it take the stored text → commit
- [ ] 4.8 stress-display: `When the user generates speech`, `Then the engine is asked to speak "…"` and `Then speak-text.txt holds "…"` — [senior-qa] the driver's test engine client and the saved file; expected green; if red, [senior-dev] fixes → commit
- [ ] 4.9 Code review of group 4

## 5. Editing a drawn accent (stress-display, design D6)

- [ ] 5.1 `Given the caret is just before the "…" of "…"` and `Given the caret is just after the "…" of "…"` — [senior-qa] driver caret by letters
- [ ] 5.2 stress-display: `When the user presses Backspace` and `When the user presses Delete` — [senior-qa] expected green, since a display replacement is removed whole. If red, [senior-dev] fixes → commit
- [ ] 5.3 stress-display: `When the user moves the caret one character right` and `Then the caret ends up just after the "…" of "…"` — [senior-qa] expected green; if red, [senior-dev] fixes → commit
- [ ] 5.4 stress-display: `When the user double-clicks the "…" of "…"` and `Then the selection is the word "…"` — [senior-qa] red: only `у́` is selected → [senior-dev] green: Patch 7 in vendored `runtime/selection/click.rs::unit_at`, with `PATCH` comments, a test, and a "Patch 7" section in `crates/desktop/vendor/README.md` → commit
- [ ] 5.5 stress-display: `When the user moves the caret one word right` — [senior-qa] expected green, landing just after `у́`; if not, stop and ask, because rune-edit stays unpatched (design D6)
- [ ] 5.6 Code review of group 5

## 6. The stress button and the Stress action (stress-placement, design D3, D4)

- [ ] 6.1 stress-placement: `Then the stress button is <state>` and `Given exact Ukrainian stress is on` — [senior-qa] red: no such element → [senior-dev] green: `icons::STRESS` (`stroke_icon!`), the `speak-stress` button between the Clear/Open group and Marks, shown when `applies(language)` → commit
- [ ] 6.2 `Given the caret is just before the last "…" of "…"`, `Given the caret is at the end of the text` and `Given the "…" of "…" is selected` — [senior-qa] driver caret and selection
- [ ] 6.3 stress-placement: `When the user presses the stress button` — [senior-qa] red: the stored text does not change → [senior-dev] green: `stress::target` and `stress::action`; the handler applies the edit inside `undo_group` and sets `focused = true` → commit
- [ ] 6.4 stress-placement: `Then the stress button is greyed out` — [senior-qa] red → [senior-dev] green: the button is enabled only when `target(...)` is some → commit
- [ ] 6.5 stress-placement: Rule `A word keeps one main stress` — [senior-qa] its rows red for the right reason → [senior-dev] green: every other main stress mark in the word is removed and graves elsewhere are kept → commit
- [ ] 6.6 stress-placement: Rule `Acting on a stressed vowel removes its mark` — [senior-qa] rows red → [senior-dev] green, including a capital that the removed mark was hiding → commit
- [ ] 6.7 stress-placement: Rule `Capitals count only where the engine reads them` — [senior-qa] rows red → [senior-dev] green → commit
- [ ] 6.8 stress-placement: `Then the selection is the "…" of "…"`, `Then the caret ends up at the end of the text` and `Then the caret ends up next to the "…" of "…"` — [senior-qa] red: the caret moves → [senior-dev] green: put the caret and selection back through the edit's letter map → commit
- [ ] 6.9 stress-placement: `When the user undoes once` and `When the user redoes once` — [senior-qa] expected green from `undo_group`; if red, [senior-dev] fixes → commit
- [ ] 6.10 Code review of group 6

## 7. The stress shortcut and the stress-click (stress-placement, design D4)

- [ ] 7.1 stress-placement: `Given the keyboard layout is <…>` and `When the user presses the stress shortcut` — [senior-qa] the driver sends `Key::Command('\'')` with the primary modifier, which is what the window gives on each layout; red → [senior-dev] green: `TextArea::on_key`, run before its Ctrl/Cmd+Enter check; the handler takes the key with no Shift or Alt and returns `true` even with no target vowel → commit
- [ ] 7.2 stress-placement: `Given the keyboard focus is outside the text box` — [senior-qa] red or green → [senior-dev] if red, the shortcut acts only while the text box has focus → commit
- [ ] 7.3 stress-placement: `When the user stress-clicks the "…" of "…"` (and `the <…> of`) and `Then the text box has the keyboard focus` — [senior-qa] the driver presses with the platform's primary modifier; red → [senior-dev] green: `TextArea::on_press` wired to `on_input_press`. It acts on a single click on a vowel or on a `+` that has its vowel, claims the press and sets `focused = true` → commit
- [ ] 7.4 stress-placement: Scenario Outline `A stress-click that is an ordinary click`, and `When the user clicks the "…" of "…"` — [senior-qa] rows red or green → [senior-dev] green: a consonant, English or a plain click falls through to Rune → commit
- [ ] 7.5 Code review of group 7

## 8. Finding and naming the stress button (stress-placement, design D5)

- [ ] 8.1 `Given the app runs on <…>` (also `Windows`) — [senior-qa] the driver sets the platform
- [ ] 8.2 stress-placement: `When the user points at the stress button` and `Then its tooltip names "…"` — [senior-qa] red → [senior-dev] green: `stress_keys(platform)`, and `speak.stress_button` in `en.json` filled through `tf` → commit
- [ ] 8.3 stress-placement: `When a screen reader reads the text box head` and `Then it names the stress button` — [senior-qa] the label in the element tree; expected green, since `icon_button_if` uses one text for both; if red, [senior-dev] fixes → commit
- [ ] 8.4 Code review of group 8

## 9. Captions, guide and locales (stress-hint, design D7)

- [ ] 9.1 `Given the app's language is English`, `Given Speak is in <…> mode` and `Given Speak is in Text mode` — [senior-qa] driver settings
- [ ] 9.2 stress-hint: `Then the stress hint reads "…"` and `Then no stress hint is shown` — [senior-qa] red for Belarusian → [senior-dev] green: `be` joins the Russian branch of `language_row` with `з+амак` → commit
- [ ] 9.3 stress-hint: `Then the action line names "…" and "…"`, `Then the action line is shown` and `Then no action line is shown` — [senior-qa] red → [senior-dev] green: `speak.stress_action` through `tf` in Text mode for a stress language, after the hint or `speak.stress_exact` → commit
- [ ] 9.4 stress-hint: `When the user opens the guide under Marks`, `Then its Word stress section names "…", a capital vowel, the acute accent, "…" and "…"` and `Then its line on Exact Ukrainian stress names "…"` — [senior-qa] red → [senior-dev] green: `speak.guide_stress_text` and `speak.guide_stress_exact` move to `tf` with `{click}` and `{keys}` → commit
- [ ] 9.5 stress-hint: `Given the 16 locales of the app`, `When the stress texts of each locale are checked` and `Then every locale has each stress text with the English text's placeholders` — [senior-qa] red → [senior-dev] green: the 15 other locales get translations that keep the placeholders → commit
- [ ] 9.6 Code review of group 9

## 10. Documentation and checks by hand

- [ ] 10.1 [senior-dev] `docs/usage.md`, "Word stress (Ukrainian)": add the Stress button, shortcut and stress-click, the drawn accents and Belarusian. Keep "in both Text and Book" true for the marks, and say the action line is Text only. If `docs/architecture.md` lists the desktop's UI modules, add `stress.rs` and the shared cases → commit
- [ ] 10.2 [senior-dev] `CHANGELOG.md` and the 15 files in `docs/changelog/`, in the style of #466 → commit
- [ ] 10.3 Go through CONTRIBUTING "Licence matters at each release" and confirm that nothing in it is touched: models, Commercial mode, the mark, prices and what the app sends all stay as they are
- [ ] 10.4 Ask the user to check by hand on macOS:
  - ⌘-click and ⌘+' on the US, Russian and Ukrainian layouts;
  - Ctrl+click still opens the context menu;
  - accents in `за́мок`, `ЗА́МОК` and `а̀втомо̀того́нщих` are not clipped;
  - optionally, the `--inspect-socket` check
- [ ] 10.5 Check by hand on Linux, or ask the user for Windows: Ctrl+click, Ctrl+' and Ctrl+Э or Ctrl+Є, and the same accent screenshot. Save the screenshots in `docs/superpowers/screenshots/`

## 11. Completion

- [ ] 11.1 Run the full suite: every scenario passes, zero pending or undefined steps, HTML report written
- [ ] 11.2 Run CONTRIBUTING "Checks": ruff format and check, `cargo fmt --all --check`, `cargo clippy --workspace --all-targets -- -D warnings`, `cargo test --workspace`, `uv run --group test pytest`
- [ ] 11.3 Code review of the whole change in a new Codex worker; send findings to their owners and run the tests again
- [ ] 11.4 Run `openspec validate add-click-to-stress --type change --strict` before archive. OpenSpec 2.4.1 warns about each fenced-Gherkin `Scenario:` (it wants WHEN and THEN outside the fence), so agree with the user how to handle those warnings
- [ ] 11.5 After the owner agrees (2.4): branch from `upstream/master` and pick only the code commits. Done when `git diff --stat upstream/master...HEAD` shows no fork-only path (`openspec/`, `acceptance-tests/`, `adr/`, `glossary/`, agent folders, `docs/superpowers/`). Write short PR text with the screenshots in the first comment. Ask the user before pushing or opening the PR
- [ ] 11.6 Update `docs/superpowers/README.md` with the state of the change, the issue and the PR
