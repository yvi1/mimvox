## Why

A wrong word in a long Speak **result** can be corrected in the text, but to hear it in its place the user makes the
whole text again. That takes as long as the first time and can change **parts** that were good. Since #523 a stress
takes one action to correct, so the speech is now the slow half; the owner agreed to this change in #530 on 2026-12-25.

## What Changes

The owner's answers in https://github.com/tarpetos/mimvox/issues/530 and the owner's mockup set the design. A **part**
is what Speak already makes in one go, and saving makes a new **result**.

What a **result** keeps, and which **results** open (`result-parts`):

- From now on a Speak **result** records its **result settings** as they were really used, not as "auto". Each **part**
  records its original text with its marks, its style and speed, the places Normox reads differently with their words,
  whether a paragraph ends after it, and enough to tell later that the voice changed. A **result** made through the HTTP
  API or MCP gets the same record.
- Such a **result** has a Parts button. On one from an older Mimvox the button is greyed out, with a note to make the
  text again. A file without any record, or one that no longer fits its record, does not open either, each with its
  reason.
- In Commercial mode a **result** made without a licence does not open as **parts**: what was made in Personal mode
  stays non-commercial. The engine refuses it too, not only the button. If the mode changes while it is open, the view
  closes.
- The **parts view** takes the place of Speak's text, which is unchanged when the view closes and is not sent while it
  is hidden. It lists the **parts** with play button, text and length; one **part** is open at a time. **Play all**
  starts from the first **part**. With a **part** open the button says **Play from here** and starts one **part** before
  it, so that the join is heard too. The queue's autoplay starts nothing in between.
- A scale at the side is the scrollbar too. Style shows the **result settings**, locked. Everything works from the
  keyboard and has a screen-reader name, and the view stays usable with 1,000 **parts**.

From a wrong **part** to a better **take** (`part-retakes`):

- A **part**'s text box has Speak's Marks, Normox, undo and redo, by the language and model of the **result**. A change
  of the text ticks the **part**; taking it back unticks it, unless the user ticked it.
- **Make again** makes the open **part** or all ticked ones; Select all ticks every **part**. One press adds one
  **retake task** at the end of the queue; **parts** sent while a task of the same **result** still waits join it. The
  task keeps the texts as they were at the press, and its **parts** are locked until they are made. The user can leave
  the view.
- A changed text that is no longer than a usual **part** is spoken in one piece. A longer one, or one with several paragraphs,
  styles or speeds, is cut in pieces that become one **take**.
- A stopped or failed task keeps the **takes** it made, and its other **parts** are ticked again. A task cut off by closing
  the app or by an engine that stopped goes on with the **parts** it has not made.
- A new **take** becomes the **chosen take** and is marked as new until it is played. It does not play by itself. Each
  **take** keeps its own text and the licence it was made under, or that there was none.
- Choosing a **take** puts its text in the text box and drops the **part**'s **unmade edit**. Every **take** but the
  **original take** can be deleted, after a question in its row. When the **chosen take** is deleted, the one before it
  is chosen.
- The bottom line counts **parts**, **changed parts** and those with a **take** not played yet; a click goes to the next
  one. The scale marks them and the ticked ones, and a click there goes to the **part**.
- **Takes** stay with their **result** until they are saved or deleted, also after a restart, and so do the choice and
  **unmade edits**. The card says "New takes in 3 parts, not saved". Deleting the **result** deletes them and ends its
  task.
- A **result** made under a licence that has **takes** made without one does not open in Commercial mode either: the
  user first saves or deletes them in Personal mode.
- If the voice changed since, a line says that new **takes** can sound different. If the voice is gone, or the voice,
  the model or another part of the **result settings** is missing or not allowed in this mode, the **parts** open and
  play and Make again is off with the reason. Nothing else speaks in its place.

A new **result** (`retake-saving`):

- **Save as a new result** joins the **chosen take** of every **part**, with the same pauses, in the Save as format of
  Results. The new **result** has a full record of its own, so subtitles, video export and Parts work on it. Each piece
  of a longer **take** is a **part** there. Its text is the original text of the **chosen takes**, with their
  paragraphs.
- Its licence comes from its sound, never from the mode it is saved in: all licences of its **parts**, and none when one
  of them was made without. The file's tag, the record and the card agree.
- Saving needs a **changed part** and no **retake task** of this **result** under way. With **unmade edits** the app
  first says how many **parts** have them and offers to save without them or to go back.
- Only when the new file and its record are on disk are the first **result**'s **takes** and **unmade edits** deleted.
  If saving fails, also because the format cannot be made, everything stays and the app says why. The first **result**'s
  file never changes.

Stress in a **part** whose language is a **stress language**: the **stress button** and **stress shortcut** work in its
text box (`stress-placement`), a **stress accent** there is ordinary text (`stress-marks`), and the **stress hint**, the
**action line** and the guide follow the language of the **result** (`stress-hint`). A word after a style or speed mark begins
a sentence for the engine, and the **Stress action** now knows it, in Speak's own text box too (`stress-placement`).

Not in this change: a cut inside a **part** (one word, or one sentence of several); another voice or model for one
**part**; adding, deleting or moving **parts**; Book chapters, Design takes and Edit's **results**; new actions in the
HTTP API and MCP tools; telling which **take** sounds better; a warning about the quality that a lossy format loses.

No breaking change: older **results** list, play and export as before, an older Mimvox reads the new ones, and existing
requests of the API and the MCP server keep working.

## Capabilities

### New Capabilities

- `result-parts`: what a Speak **result** records about its settings and **parts**, which **results** open as **parts**
  in each mode and what the user is told about the others, and the **parts view** itself: list, playing, scale, locked
  Style and accessibility.
- `part-retakes`: editing and ticking **parts**, the **retake task** in the queue, keeping, choosing, marking and
  deleting **takes**, their counts and marks, and when making again is off or **takes** keep a **result** closed.
- `retake-saving`: the new **result** made of the **chosen takes**: when saving is possible, the question about **unmade
  edits**, the joined sound with its times, text, format and licence, and what is left of the first **result**.

### Modified Capabilities

- `stress-placement`: the **stress button** and the **stress shortcut** also work in a **part**'s text box, by the
  language of the **result** instead of the one in Style. A capital vowel after a mark that changes the style or the
  speed counts as at a sentence start.
- `stress-marks`: the **stress accent** as ordinary text also covers a **part**'s text, which `speak-text.txt` does not
  hold and Generate does not send.
- `stress-hint`: in the **parts view** the captions and the guide follow the language of the **result**.

## Impact

- Engine (Python, `engine/src/mimvox_engine/`): `tts.py` (original text of each cut, making **parts** again, joining),
  `results.py` (the record), `media.py` (deleting), `voices.py`. `licence.py` already has the rule for joined sound.
- Protocol: new methods to read **parts**, make **takes** and save, and an optional field of `tts.generate` for the
  places Normox reads differently. Other programs also see new fields in `outputs.list` and `tts.done` and a new event
  when a **result** was deleted; `docs/protocol/05-speech.md` and `06-results.md`.
- Saving of every **result** (`media.py`): a new one takes a name that no other **result** has, whatever its format.
- `stress.rs`: the app reads a capital vowel after such a mark as the engine does, a fault that is there today.
- App (Rust): `crates/engine-client`, and in `crates/desktop/src/ui/` a new module for the **parts view**, `speak.rs`,
  `queue/` (a new kind of item), `playbar.rs`, `history.rs`, and `normox.rs`, `marks.rs` and `stress.rs`, of which the
  first two know only Speak's own text box today.
- Disk: a folder for **takes** in the data folder, which grows until the user saves or deletes them, and a small file for
  edits that no engine has taken yet. The Windows uninstaller and the data folder's description in `docs/usage.md` have
  to know both.
- Texts and docs: labels in the 16 files of `crates/desktop/locales/`, `docs/usage.md`, `CHANGELOG.md` and the 15 files
  of `docs/changelog/`.
- Licence: Commercial mode refuses something new, so the change goes through "Licence matters at each release" in
  `CONTRIBUTING.md`.
- Upstream process: one PR from `upstream/master`, as the owner asked. `openspec/`, `glossary/`, `adr/`,
  `docs/superpowers/` and the agent folders stay in the fork.
