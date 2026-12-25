Roles: `[senior-qa]` writes the step definitions and proves the scenario red for the right reason. `[senior-dev]` makes it
green, test-first, with unit tests of its own (`cargo test`, `engine/tests`). Then commit. `[senior-qa → senior-dev]` names
that whole cycle; its text says what the green part has to bring.

- This change has about 300 new steps, so a task stands for one scenario and brings the steps that are new in it. A step
  is written and seen red in the task that first needs it, never ahead.
- A scenario marked "expected green" still gets its run recorded. If it is red, its owner fixes it in the same task.
- Code commits touch only upstream paths, so that they can be picked onto a branch from `upstream/master`. Commits to
  `acceptance-tests/` are separate from them.
- Each new locale key lands in all 16 locales in the commit that first uses it.
- Each group with commits ends with the code review of the apply guidance.
- Builds use `CARGO_INCREMENTAL=0` and the shared `target/`, without release builds; look at the free disk space before
  each group.

## 1. Harness (ADR 0002, ADR 0006, design D12)

`acceptance-tests/` exists, so the first-time setup is skipped. What this change adds to it:

- [ ] 1.1 Ask the user to bring the fork's `master` up to `upstream/master` (at `afadc207` or later: the order shared with the API's jobs, `aio.finish_or_stop`), then [senior-qa] builds the driver against it and runs the suite on `openspec/specs/`. Done when every scenario that is in force passes
- [ ] 1.2 [senior-qa] The fake engine hands `tts.generate`, `outputs.*` and `text.normox` to the engine's own handlers from `engine/src`, in the test group's Python, as `engine_forms.py` does. `_generate` runs as it is; a scenario that gives the engine a wrong setting before the record is written must turn red. Done when its harness tests pass and the suite of 1.1 is still green
- [ ] 1.3 [senior-qa] What stands in for the models: a speech backend that makes 44.1 kHz sound whose length and pitch follow from the text, the style and the speed, with a way to ask for a length ("a new take of 4.0 s"), to hold a job after a given **part**, to kill the engine at a named moment and to keep it from starting; an MP3 encoder that can fail and counts its calls; converters that copy; a small Normox table for Russian and English ("5 км" is "пять километров"), with Russian among the languages it reads. The same request gives the same samples
- [ ] 1.4 [senior-qa] The fake engine takes a mode and a licence number (`MVX-0427193`, `MVX-0000011`), voices with their clips, trained models and origins, and models that are there, refused or not, all changeable during a scenario
- [ ] 1.5 [senior-qa] The driver gets its own `audio` module with the interface of the app's, on a clock that the scenario moves, and settles the player, Results and the queue as the app does. It can end as the user closes the app or at once, also at a moment that the fake engine names, start again on the same data folder, and say what plays and from where. Done when a harness test plays a **result** to its end, loops it, drags the seek bar and lets the queue's autoplay go on
- [ ] 1.6 [senior-qa] Add `pages/parts.py` (page object of the **parts view**) and extend the README. Run `--lint` and `--dry-run`: only steps of this change are undefined
- [ ] 1.7 Code review of group 1

## 2. One text box for Speak and for a part (design D10), without a change of behaviour

- [ ] 2.1 [senior-dev] Add `TextBox` (a `TextEdit`, its Normox places, its open menu) and `AppState::text_box()` with the language, the model and the stress reading of the box on the screen. Speak's box is the only one. `normox.rs` reads it instead of `s.speak`. Done when the tests of `normox.rs` and `speak.rs` pass without a change of what they expect → commit
- [ ] 2.2 [senior-dev] The same for `marks.rs` and the **stress button**, shortcut, hint, **action line** and guide → commit
- [ ] 2.3 [senior-qa] Run the suite on `openspec/specs/`. Every scenario passes, as in 1.1
- [ ] 2.4 Code review of group 2. Nothing builds on this group before its blocking findings are fixed

## 3. The record says how a result was made (result-parts; ADR 0004, design D1, D2)

- [ ] 3.1 [senior-qa → senior-dev] result-parts: `Auto is recorded as the model that spoke`. Green: `settings` in `results.record`, filled in `_generate` from what was used after every fallback, and `sha256` of the file; unit tests for "auto", for `holos` read by OmniVoice, for a missing accent and for the native clip that "auto" chose
- [ ] 3.2 [senior-qa → senior-dev] result-parts: `Each setting is recorded`
- [ ] 3.3 [senior-qa → senior-dev] result-parts: `A style mark stays with its part`. Green: the pure function `originals(pieces, segments)`, `original`, `style`, `speed` and `samples` for each segment. A property test over random texts, marks and scripts: the slices without the added marks are the whole text, and each slice, cut on its own, gives the letters, the style and the speed of its segment
- [ ] 3.4 [senior-qa → senior-dev] result-parts: `Signs and marks at the edges are kept`. Unit tests: `[LAUGH] Hello world [slow]`, a mark that the model does not read, only signs before a mark, a sign before and one after it (`— [fast] — слово`)
- [ ] 3.5 [senior-qa → senior-dev] result-parts: `A mark on a sentence cut in pieces is on each piece`. Green: the added mark before the first spoken word that lacks it, and `mark_added`
- [ ] 3.6 [senior-qa → senior-dev] result-parts: `A mark repeated inside a sentence stays there`. Unit test: a style and a speed at once, of which only one is repeated
- [ ] 3.7 [senior-qa → senior-dev] result-parts: `A number that only the speech says in words`. Green: the field `spoken_pieces` of `tts.generate`, sent by the app with a highlighted place, and `pieces` in the record; unit test for `normox: true`
- [ ] 3.8 [senior-qa → senior-dev] result-parts: `Spoken words that a program sends alone`
- [ ] 3.9 [senior-qa → senior-dev] result-parts: `A highlighted place that is cut in two`. Unit test: when the walk loses its place, the sound is saved, the record has no `original` and the log says where
- [ ] 3.10 [senior-qa → senior-dev] result-parts: `Paragraphs are recorded`
- [ ] 3.11 [senior-dev] The **voice fingerprint** (`voice` of each segment) of what was used: the user's clip in every case, the native clip when it spoke, the trained model and its index with RVC. Unit tests: another user's clip changes it with every accent and converter, also when only its pitch counts (native clip with RVC); the others change it when they were used and not when they were not; a missing index does, moving the data folder does not → commit
- [ ] 3.12 [senior-dev] `spoken_pieces` in `crates/api/openapi/methods.json` and `docs/protocol/05-speech.md`, the new fields in the sidecar text of `docs/protocol/06-results.md` → commit
- [ ] 3.13 Code review of group 3

## 4. Which results open (result-parts; ADR 0005, design D4, D7)

- [ ] 4.1 [senior-qa → senior-dev] result-parts: `Which results open`. Green: the module `parts.py` with `parts.open`, marked `internal`; the fields `sha256` and `parts` of `outputs.list` and `tts.done`, also put on a card that is shown already; the Parts button on a Speak card with its reason; a view that shows only the number of **parts**
- [ ] 4.2 [senior-qa → senior-dev] result-parts: `A result of the HTTP API can be opened as parts`. Expected green after 3.1 and 4.1
- [ ] 4.3 [senior-dev] Declare the six methods of D4 as `internal`. A test in `crates/api` and one in `crates/mcp`, each with an engine that records what reaches it: none of the six does, also with `"queue": true` → commit
- [ ] 4.4 [senior-qa → senior-dev] result-parts: `A file that was changed does not open`. Green: `parts.open` compares `sha256`. Unit tests: a file of the same length with another sound does not open either, nor does another **result** with its own record under the name of the card, before and after a restart of the app
- [ ] 4.5 [senior-qa → senior-dev] result-parts: `The mode and the licence decide`. Green: `licence.check_file` in `parts.open` and in the field of `outputs.list`
- [ ] 4.6 [senior-qa → senior-dev] result-parts: `The engine refuses a result made without a licence`. Green: `parts.make` with its checks only, reason `personal_file`; it makes nothing yet
- [ ] 4.7 Code review of group 4

## 5. The parts view (result-parts; design D10)

- [ ] 5.1 [senior-qa → senior-dev] result-parts: `Speak's text comes back as it was`. Green: `ui/parts.rs`, `parts/view.rs`, the head with the way back, the closed rows with number, text and length, all after the owner's mockup. Unit test: caret and undo steps of Speak's text stay
- [ ] 5.2 [senior-qa → senior-dev] result-parts: `The hidden text is not sent`
- [ ] 5.3 [senior-qa → senior-dev] result-parts: `A restarted engine does not get the hidden text`
- [ ] 5.4 [senior-qa → senior-dev] result-parts: `One part is open at a time`. Green: the open row with its own `TextBox`
- [ ] 5.5 [senior-qa → senior-dev] result-parts: `Another result's parts take its place`. Green: `state.json` with the **unmade edit**, `parts.note` and the outbox of D3; also for Open in Speak from the queue. Unit tests: one change at a time in the order of the actions; sent again after a restart of the engine; the mode, the data folder and quitting wait for it, and do not without an engine
- [ ] 5.6 [senior-qa → senior-dev] result-parts: `The settings are those of the result`. Green: Style locked, with its sentence
- [ ] 5.7 [senior-qa → senior-dev] result-parts: `Speak's own settings come back`
- [ ] 5.8 [senior-qa → senior-dev] result-parts: `A part can be opened and played from the keyboard`. The scenario stops at reaching the button; the sound comes in group 11
- [ ] 5.9 Code review of group 5

## 6. The list and its scale (result-parts; design D11)

- [ ] 6.1 [senior-qa → senior-dev] result-parts: `A click on the scale goes to that place`. Green: `virtual_rows` keyed by the number of the **part**, `parts/scale.rs` with its thumb. Unit tests: the thumb follows the scroll, dragging sets it, an open row changes the places of the marks after it, and a row closed outside the screen changes them back
- [ ] 6.2 [senior-qa → senior-dev] result-parts: `A short list needs no scale`
- [ ] 6.3 [senior-qa → senior-dev] result-parts: `The keyboard goes on past the screen`. Unit test: with 1,000 **parts** fewer than 200 rows are built, also after a jump to the end and with the focus left on a row far away
- [ ] 6.4 Code review of group 6

## 7. Editing a part (part-retakes, result-parts, stress-placement, stress-marks, stress-hint)

- [ ] 7.1 [senior-qa → senior-dev] part-retakes: `Undo and redo work on the part`. Unit test: Redo
- [ ] 7.2 [senior-qa → senior-dev] part-retakes: `The tools follow the language of the result`. Green: `text_box()` gives the open **part**'s box with the language of the **result**
- [ ] 7.3 [senior-qa → senior-dev] part-retakes: `Marks follow the model of the result`
- [ ] 7.4 [senior-qa → senior-dev] part-retakes: `Normox needs an open part`
- [ ] 7.5 [senior-qa → senior-dev] part-retakes: `A change ticks the part and taking it back unticks it`. Green: the checkbox, Select all, the comparison with the **chosen take**. Unit test: an emptied box is no change
- [ ] 7.6 [senior-qa → senior-dev] result-parts: `An answer of Normox goes to the text it was asked for`. Green: each `TextBox` has its own open request. Unit test: a Generate that waits for Normox goes on when the view opens, an answer for a box that is gone does nothing
- [ ] 7.7 [senior-qa → senior-dev] part-retakes: `A part the user ticked stays ticked`
- [ ] 7.8 [senior-qa → senior-dev] part-retakes: `A change of the spoken words alone ticks the part`
- [ ] 7.9 [senior-qa → senior-dev] result-parts: `A screen reader hears which part a button belongs to`
- [ ] 7.10 [senior-qa → senior-dev] stress-placement: `In a part the language of the result decides`
- [ ] 7.11 [senior-qa → senior-dev] stress-placement: `The stress button acts on the text of the part`
- [ ] 7.12 [senior-qa → senior-dev] stress-placement: `The shortcut works in a part`
- [ ] 7.13 [senior-qa → senior-dev] stress-placement: the three new rows with `[slow]` in `Capitals in names and all-caps words`. Green: `stress.rs` begins a new piece where a mark changes the style or the speed; such texts in the shared cases of the app and the engine, cut by `segment_text` before `take_marks` reads them. A sound mark stays in the text and begins nothing
- [ ] 7.14 [senior-qa → senior-dev] stress-placement: `A mark begins a sentence only when the model uses it`. Green: the marks of the model from `marks::reader`. Unit test: the same in the box of a **part**, with the model of the **result**
- [ ] 7.15 [senior-qa → senior-dev] stress-marks: `A part does not touch Speak's saved text`
- [ ] 7.16 [senior-qa → senior-dev] stress-hint: `The hint follows the result in the parts view`
- [ ] 7.17 [senior-qa → senior-dev] stress-hint: `The action line follows the result in the parts view`
- [ ] 7.18 [senior-qa → senior-dev] stress-hint: `The guide follows the result in the parts view`
- [ ] 7.19 [senior-qa] Run every scenario of the three stress capabilities: those of Speak's own box are still green
- [ ] 7.20 Code review of group 7

## 8. Making parts again in the engine (part-retakes; ADR 0005, design D3, D5, D8)

- [ ] 8.1 [senior-dev] Split `_generate`: speaking a list of segments into marked chunks becomes a function of its own. No change of behaviour: the engine's tests pass as they are → commit
- [ ] 8.2 [senior-qa → senior-dev] part-retakes: `The settings of the result are used`. Green: `parts.make` as a job of `start_exclusive`, sent only when `queue.json` holds the task, the **take**'s WAV and then `state.json`, `parts.made` and `parts.done`; `Kind::Takes` with its `Maker` in `ui/parts/turn.rs`; Make again in the open **part**. The events go into the tables of `engine/tests/test_jobs.py` and `crates/api/src/hub.rs`, with a test that a listener of `GET /events` sees no text and no path of a **take**. Unit tests: never `first`; no fallback of `speech_language` or `pick_native`; a crash between sound and state leaves no broken state; when the queue cannot be written, nothing is sent, the task fails and its **parts** are ticked
- [ ] 8.3 [senior-qa → senior-dev] part-retakes: `A whispered part stays a whisper`
- [ ] 8.4 [senior-qa → senior-dev] part-retakes: `Two short sentences stay in one piece`. Green: `segment_text(fixed=LATER_TOKENS)` for a changed text only
- [ ] 8.5 [senior-qa → senior-dev] part-retakes: `A style in the middle makes two pieces`
- [ ] 8.6 [senior-qa → senior-dev] part-retakes: `A text too long for one part becomes one take`
- [ ] 8.7 [senior-qa → senior-dev] part-retakes: `A long text without spaces stays one piece`. Expected green after 8.4; the text is longer than `LATER_TOKENS` by the count of the backend
- [ ] 8.8 [senior-qa → senior-dev] part-retakes: `An emptied text box makes the chosen take's text again`
- [ ] 8.9 [senior-qa → senior-dev] stress-marks: `The engine gets the accent of a part`
- [ ] 8.10 Code review of group 8

## 9. The retake task in the queue (part-retakes; design D5)

- [ ] 9.1 [senior-qa → senior-dev] part-retakes: `Several parts are one task`. Green: Make again at the bottom with its number; the row of the task with the **result** and its **parts**, shortened when there are many
- [ ] 9.2 [senior-qa → senior-dev] part-retakes: `A part with nothing to say does not stop the others`. Green: `parts.skipped`
- [ ] 9.3 [senior-qa → senior-dev] part-retakes: `Later parts join a task that waits`. Unit test: the task keeps its place among the jobs of other programs
- [ ] 9.4 [senior-qa → senior-dev] part-retakes: `Parts sent while a task is being made wait in another one`
- [ ] 9.5 [senior-qa → senior-dev] part-retakes: `A waiting part is locked`. Unit test: Select all leaves locked **parts** out
- [ ] 9.6 [senior-qa → senior-dev] part-retakes: `The task goes on when the view is closed`. Green: the field `takes` of `outputs.list` and of the events, and the line on the card, also on a card from an older page. Unit test: `awake.rs` holds the computer awake until `parts.done` or `parts.error`
- [ ] 9.7 [senior-qa → senior-dev] part-retakes: `A stopped task`. Green: a made **part** leaves `params`, `about` keeps what the row shows and the `sha256`, Try again is not shown. Unit tests: a failed task leaves the same; the row still names all its **parts** at the end; a move of the data folder changes both paths
- [ ] 9.8 [senior-qa → senior-dev] part-retakes: `A task that was cut off by closing the app`. Green: the flag for kinds that go on by themselves, the ids of D5 with their answers. Unit tests: the app ends between the engine's write and its own, also at the last **part** and at a skipped one, and no second **take** is made
- [ ] 9.9 [senior-qa → senior-dev] part-retakes: `The app is killed as soon as a task starts`. Unit test: a second press that joins a waiting task is on disk before `parts.make` is sent
- [ ] 9.10 [senior-qa → senior-dev] part-retakes: `A made part is sent again while its task still waits`
- [ ] 9.11 [senior-qa → senior-dev] part-retakes: `Opening the parts from the queue`
- [ ] 9.12 [senior-qa → senior-dev] part-retakes: `Open parts on a deleted result`
- [ ] 9.13 [senior-qa → senior-dev] part-retakes: `Open parts when another result has the name now`. Green: the `sha256` of `about`
- [ ] 9.14 [senior-dev] An older version keeps the new kind in `queue.json`: a test with a saved file → commit
- [ ] 9.15 Code review of group 9

## 10. Takes (part-retakes; design D3, D4)

- [ ] 10.1 [senior-qa → senior-dev] part-retakes: `The new take is chosen and not played`. Green: the list of **takes** in the open row
- [ ] 10.2 [senior-qa → senior-dev] part-retakes: `The same text is not repeated for each take`
- [ ] 10.3 [senior-qa → senior-dev] part-retakes: `Choosing an older take brings back its text`. Unit tests: Undo and Redo are empty and the **unmade edit** is gone after it; a **take** of a locked **part** cannot be chosen
- [ ] 10.4 [senior-qa → senior-dev] part-retakes: `An edit from before the choice does not come back`
- [ ] 10.5 [senior-qa → senior-dev] part-retakes: `Deleting a take`. Green: `parts.delete_take`. Unit tests: a **take** of a locked **part** cannot be deleted; to delete one that is gone is no error
- [ ] 10.6 [senior-qa → senior-dev] part-retakes: `A deleted take is not made again`
- [ ] 10.7 [senior-qa → senior-dev] part-retakes: `Deleting asks first`
- [ ] 10.8 [senior-qa → senior-dev] part-retakes: `The original take cannot be deleted`
- [ ] 10.9 Code review of group 10

## 11. Playing (result-parts, part-retakes; design D9)

- [ ] 11.1 [senior-qa → senior-dev] result-parts: `Where playing starts`. Green: `parts.play` with one WAV of the run in `tmp/play` and the time of each **part**, the row that plays marked. Unit test: Play all without a **changed part** plays the file of the **result**
- [ ] 11.2 [senior-qa → senior-dev] result-parts: `The chosen take plays in its place`. Unit tests: a **take** deleted while it plays, alone or in a run, stops; an answer that comes after a deletion or another choice does not play; a **take** of a locked **part** plays
- [ ] 11.3 [senior-qa → senior-dev] result-parts: `Loop repeats the run`
- [ ] 11.4 [senior-qa → senior-dev] part-retakes: `Playing takes the mark away`. Unit tests: in a run a **take** counts as played when it is reached; dragging the seek bar over it, or pausing there, does not count
- [ ] 11.5 [senior-qa → senior-dev] result-parts: `Autoplay waits for the end of the run`. Unit test: a text that is being made does not start to play while `parts.play` is on its way
- [ ] 11.6 Code review of group 11

## 12. Counts and marks (part-retakes; design D11)

- [ ] 12.1 [senior-qa → senior-dev] part-retakes: `The line at the bottom`. Unit test: the plural forms of every locale
- [ ] 12.2 [senior-qa → senior-dev] part-retakes: `Going to the next changed part`. Unit test: the same for the next **part** not played yet, over the end
- [ ] 12.3 [senior-qa → senior-dev] part-retakes: `The progress of a task`
- [ ] 12.4 [senior-qa → senior-dev] part-retakes: `The scale marks ticked and changed parts`. Unit test: marks nearer than 4 px become one that opens the first
- [ ] 12.5 Code review of group 12

## 13. Takes stay, and their licences (part-retakes, result-parts; design D3, D7)

- [ ] 13.1 [senior-qa → senior-dev] part-retakes: `A restart keeps takes and edits`. Unit tests: an edit is sent a second after the last key and when the app quits; another **result** with the same name does not get the **takes**
- [ ] 13.2 [senior-qa → senior-dev] part-retakes: `An edit without an engine survives closing the app`. Green: `parts-unsent.json`, written while no engine runs and when the app quits, sent first at the next start. Unit tests: two seconds without an answer at quitting; a change sent twice; one for a **result** that is gone is dropped; the file moves with the data folder
- [ ] 13.3 [senior-qa → senior-dev] part-retakes: `Deleting the result ends its task`. Unit test: deleted just before a write, nothing comes back in `takes/`
- [ ] 13.4 [senior-qa → senior-dev] part-retakes: `Another program deletes the result`. Green: the event `outputs.deleted`, in the tables of `engine/tests/test_jobs.py` and `crates/api/src/hub.rs`; `outputs.delete` under the lock of the **result**. Unit test: file and record replaced while a **part** is being made, nothing is written and the job ends with `result_changed`
- [ ] 13.5 [senior-qa → senior-dev] part-retakes: `Another program deletes a result whose task waits`
- [ ] 13.6 [senior-qa → senior-dev] part-retakes: `Takes of a result that was deleted elsewhere`. Unit tests: only the file is gone, only the record is gone; nothing is deleted when `outputs/` cannot be listed
- [ ] 13.7 [senior-qa → senior-dev] result-parts: `The mode changes while the parts are open`. Green: the open view asks `parts.open` when the engine is ready again; a running task holds the change back. Unit test: an edit made just before the change is kept
- [ ] 13.8 [senior-qa → senior-dev] part-retakes: `A licensed result with a personal take`. Green: the reason `personal_takes`; after a change of the mode the cards of all loaded pages are asked for again
- [ ] 13.9 [senior-qa → senior-dev] part-retakes: `Takes made under the licence do not close it`
- [ ] 13.10 [senior-qa → senior-dev] part-retakes: `The engine refuses to save beside a personal take`. Green: `parts.save` with its checks only; it saves nothing yet
- [ ] 13.11 Code review of group 13

## 14. When the voice or the model cannot speak (part-retakes; design D8)

- [ ] 14.1 [senior-qa → senior-dev] part-retakes: `When takes can be made`. Unit test: the native clip of the **result** is not there any more
- [ ] 14.2 [senior-qa → senior-dev] part-retakes: `A model that Commercial mode does not allow`
- [ ] 14.3 [senior-qa → senior-dev] part-retakes: `A voice that Commercial mode does not allow`
- [ ] 14.4 [senior-qa → senior-dev] part-retakes: `A voice of unknown origin`
- [ ] 14.5 [senior-qa → senior-dev] part-retakes: `The model goes while a task waits`
- [ ] 14.6 Code review of group 14

## 15. Saving (retake-saving; design D6, D7)

- [ ] 15.1 [senior-dev] Split `media.save_result` into making a file and giving it its name. A name is free only when no file, record or playback WAV has it, whatever the format, and it is held until the record is there. Names and `outputs.delete` take one lock for `outputs/`. Unit tests: a WAV and an MP3 of one second, one after the other and at once, get two names. The tests of Speak and Edit pass as they are → commit
- [ ] 15.2 [senior-qa → senior-dev] retake-saving: `When saving is possible`. Green: the button at the bottom
- [ ] 15.3 [senior-qa → senior-dev] retake-saving: `A longer take moves what follows`. Green: cutting in the middle of the pauses, joining, the record with its new times
- [ ] 15.4 [senior-qa → senior-dev] retake-saving: `Untouched parts keep their sound`
- [ ] 15.5 [senior-qa → senior-dev] retake-saving: `The first result stays as it is`
- [ ] 15.6 [senior-qa → senior-dev] retake-saving: `The format is the one in Results`. Unit test: each format of `formats.list` is cut and joined with a sound that has a clear end, freshly decoded and after it was played, also with a new last **part**
- [ ] 15.7 [senior-qa → senior-dev] retake-saving: `The sound comes from the result's own file`. Green: the copy in `tmp/` and its `sha256`. The step that plays the other file fails when it gives the sound of the **result**: then `tmp/play` was not empty, and the scenario would prove nothing
- [ ] 15.8 [senior-qa → senior-dev] retake-saving: `A take whose file was replaced`
- [ ] 15.9 [senior-qa → senior-dev] retake-saving: `The new result can be opened as parts`
- [ ] 15.10 [senior-qa → senior-dev] retake-saving: `The text of the new result`
- [ ] 15.11 [senior-qa → senior-dev] retake-saving: `A repeated mark stays where it is needed`. Unit test: the same for a speed mark, apart from the style
- [ ] 15.12 [senior-qa → senior-dev] retake-saving: `A repeated mark goes where nothing changed`
- [ ] 15.13 [senior-qa → senior-dev] retake-saving: `The pieces of a long take are parts`
- [ ] 15.14 [senior-qa → senior-dev] retake-saving: `Subtitles fit the new sound`
- [ ] 15.15 [senior-qa → senior-dev] retake-saving: `The voice changed between the parts`
- [ ] 15.16 [senior-qa → senior-dev] retake-saving: `The licences of the takes decide`. Green: `licence.joined`, the licence given to `results.record`. Unit tests: the tag of the file, the record and the card agree; a voice or model that is gone does not stop saving
- [ ] 15.17 [senior-qa → senior-dev] retake-saving: `A licence goes with the last part that was made under it`. Green: `licence` of a segment
- [ ] 15.18 [senior-qa → senior-dev] retake-saving: `The user goes back to the edits`
- [ ] 15.19 [senior-qa → senior-dev] retake-saving: `The user saves without the edits`
- [ ] 15.20 [senior-qa → senior-dev] retake-saving: `Nothing to ask`
- [ ] 15.21 [senior-qa → senior-dev] retake-saving: `After saving`. Green: the **takes** go last; `parts.save` is sent only when `queue.json` holds no task of the **result**; the card says how many **parts** were made again, apart from **takes** that are not saved. Unit test: the app ends right after saving, and the next start makes nothing
- [ ] 15.22 [senior-qa → senior-dev] retake-saving: `A save that fails loses nothing`. Green: the strict write of the record, no fallback to WAV, `aio.finish_or_stop`. The step for the encoder fails when the encoder was not asked
- [ ] 15.23 [senior-qa → senior-dev] retake-saving: `The engine is killed while it saves`. Green: the note in `state.json` and what the start does with it. Unit tests: the process ends after each of the five steps of D6; `outputs.delete` for the new name comes at each step, and leaves no file without its record and no record without its file; after a kill the **takes** stay when file and record do not fit
- [ ] 15.24 Code review of group 15, with an eye on every way in which Personal sound could get a licence

## 16. Texts and documentation

- [ ] 16.1 [senior-qa] result-parts: `No locale misses a text of the parts view`. Expected green, since each key arrived with its translations
- [ ] 16.2 [senior-dev] `docs/usage.md`: making a **part** again (Speak, Results, the queue), what Commercial mode refuses, `takes/` and `parts-unsent.json` in the tree of the data folder → commit
- [ ] 16.3 [senior-dev] `docs/architecture.md` (modules, the queue's kinds, the data folder) and `docs/protocol/` (`02-data.md`, `05-speech.md`, `06-results.md`: `takes/`, `parts-unsent.json`, the methods `parts.*`, the new fields of `outputs.list` and `tts.done`, the event `outputs.deleted`) → commit
- [ ] 16.4 [senior-dev] `takes` and `parts-unsent.json` in the list of `scripts/build/inno.py`, with its test if it has one → commit
- [ ] 16.5 [senior-dev] `CHANGELOG.md` and the 15 files in `docs/changelog/` → commit
- [ ] 16.6 Code review of group 16

## 17. Checks with real models and large results

- [ ] 17.1 Find out where models can run (this server has no GPU) and agree with the user who runs 17.2 and 17.3
- [ ] 17.2 For each speech model: make the same **part** twice without a change, also after a restart of the worker. The two **takes** differ. If one model repeats itself, [senior-dev] gives `parts.make` a seed from the **take**
- [ ] 17.3 Ask the user to listen, in Russian and English, with a trained and an untrained voice: pace, loudness and joins of a **take** beside its neighbours, before and after saving. Write the outcome to `docs/superpowers/notes/`
- [ ] 17.4 Measure with a script outside the repository: `outputs.list` with 50 **results** of 1,000 **parts**, before and after this change, and opening, scrolling, playing and saving a **result** of 1,000 **parts**, with the memory of the app and the engine and the space in `tmp/`. Write the numbers down; more than 0.5 s for `outputs.list` goes back to design D4

## 18. Checks by hand

- [ ] 18.1 Go through CONTRIBUTING "Licence matters at each release": this change touches Commercial mode and the mark. Write down what was checked for the PR text; ask the owner in https://github.com/tarpetos/mimvox/issues/530 only after the user agreed to the question
- [ ] 18.2 Ask the user to check on macOS and Windows: a **result** from the text to the saved second one; the scale with the mouse and a touchpad; Tab through a row; the narrowest window in German and Ukrainian; light and dark theme; a restart in the middle of a task and right after typing
- [ ] 18.3 Compare the running app with the owner's mockup in `docs/superpowers/demo/owner-part-retakes/`. List each difference with its reason. Save the screenshots, in English, in `docs/superpowers/screenshots/`

## 19. Completion

- [ ] 19.1 [senior-qa] Run the full suite: every scenario passes, zero pending or undefined steps, HTML report written
- [ ] 19.2 Run CONTRIBUTING "Checks": ruff format and check, `cargo fmt --all --check`, `cargo clippy --workspace --all-targets -- -D warnings`, `cargo test --workspace`, `uv run --group test pytest`
- [ ] 19.3 Code review of the whole change in a new Codex worker; send findings to their owners and run the tests again
- [ ] 19.4 Run `openspec validate add-part-retakes --type change --strict` before archive. Its warnings about fenced `Scenario:` blocks and long requirements are accepted, as for add-click-to-stress; anything else is fixed
- [ ] 19.5 Branch from `upstream/master` and pick only the code commits. Done when `git diff --stat upstream/master...HEAD` shows no fork-only path (`openspec/`, `acceptance-tests/`, `adr/`, `glossary/`, `docs/superpowers/`, agent folders) and the checks of 19.2 pass there. Write a short PR text; the screenshots go into the first comment. Ask the user before pushing or opening the PR
- [ ] 19.6 Update `docs/superpowers/README.md` with the state of the change, the issue and the PR
