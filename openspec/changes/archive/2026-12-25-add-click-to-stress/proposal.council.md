# Council Notes: proposal.md

## Author Summary

The draft turned the user's input and the 15 grill-me decisions into Why, What Changes, two capabilities
(`stress-display`, `stress-placement`) and Impact. It flagged on its own that the stress hint also shows in Book,
where there is no Stress action, and that `speak.stress_exact` has no `{word}` placeholder.

## Reviewer Challenges

- Blocking: the Book hint was left as a constraint with no decision.
- Blocking: "names such as `МінОборони` and all-caps words never change" is false. The engine reads that capital as
  the stress at a sentence start, and the action can still move a `+` inside an all-caps word.
- A `+` written by the action after a digit or Latin letter (`2+угол`) would be neither drawn nor read.
- `Фено́ме́н` → `феноме́н` lowercased the Ф.
- The rule to mirror is what `take_marks` and `_read` apply, graves stripped first, not `_WORD`.
- A spacing acute (`´`, `ˊ`) is also a stress mark.
- "Editing as before" was untrue: today `+` already splits a word for word motion and double-click, and Rune keeps a
  display replacement as one unit.
- Removing a `+` can turn a hidden capital into the stress (`з+амОк` → `замОк`).
- Missing: shortcut focus scope, behaviour in other languages, caret and focus after Ctrl/Cmd+click.
- Capability split: the hint lives in Text and Book and needs its own capability; nobody owned the shared mark rule.
- Minor: implementation names in What Changes, key placeholders, `speak.model_holos`, usage.md details, edge cases,
  non-US physical keys, screen-reader announcement, the mockup not matching the decisions.

## Resolutions

- Accepted, user decision: `speak.stress_hint` and `speak.stress_exact` stay as they are in Text and Book; a new
  Text-only **action line** names the action. This replaces "reword `speak.stress_exact`" from the grill-me answer,
  with the user's choice.
- Accepted, user decision: no **target vowel** where the engine would not read a `+` (`2угол`).
- Accepted, user decision: a capital the engine ignored only because of the removed mark is lowercased too.
- Accepted: corrected the `МінОборони` and all-caps claims; `Фено́ме́н` → `Феноме́н`; named the rule as what
  `take_marks` and `_read` apply; spacing acutes in the glossary's stress mark.
- Accepted in part, user decision during design: double-click selects the whole word (a small toolkit patch in the
  vendored Rune); word-by-word motion keeps Rune's stops at a stressed vowel, as at a typed `+` today, since fixing it
  would mean vendoring `rune-edit`.
- Accepted: the shortcut works while the text box has the keyboard focus; in another language or with no target
  vowel it does nothing and a modified click is ordinary; Ctrl/Cmd+click keeps the caret and selection.
- Accepted: a third capability, `stress-hint`; `stress-display` owns the shared mark rule and the engine test.
- Accepted: dropped `set_replacements` and `UNDO_KEYS` from What Changes; engine "no behaviour change; one new
  test"; usage.md items; `docs/superpowers/` and agent folders kept out of the PR; non-US keys and fonts with capitals
  in Impact.
- Rejected: moving `speak.stress_exact` to `{word}`. It is unchanged now, so touching it would only add translations.
- Deferred to specs: `м+у́ка`, `+` before a vowel with a grave, `+О` as a one-letter all-caps word, a selected `у́`
  as one vowel, Backspace by a typed acute.
- Deferred to design: which Rune display transform, the toolkit patch, how the tooltip names the key on non-US
  keyboards, what a screen reader reads, whether the result is announced, where the caret goes after a typed `+`.
- Deferred to tasks: bring the mockup in line with the decisions (caret kept, graves, capitals) before the upstream
  issue.

## Remaining Risks

- Word-by-word motion stops at a stressed vowel; double-click needs a toolkit patch.
- On non-US keyboards the physical key under `'` differs (Ä on German), so the tooltip's key name can be wrong.
- The engine reads marks on its own prepared, chunked text, so the sentence-start capital rule can differ from the
  text box in rare cases.
- `glossary/` and `adr/` are new root folders that `openspec/config.yaml` does not yet list as fork-only.
