## Context

`tts.generate` (`engine/src/mimvox_engine/tts.py`) takes `text` and, for places that Normox only highlights, `spoken`. It
cuts the spoken text with `segment_text`, makes every segment on its own in `_generate`, joins them with pauses of 200 or
480 ms and saves one file with `media.save_result`. `results.record` writes the **result record** beside it: the voice, the
language and `segments[{start, end, text}]` with the spoken words. The sound of single segments is in `<data>/tmp`, which
is emptied at every engine start.

Read in the code at `322a18ac`, checked again at `afadc207`, and deciding for this design:

- The record has no model, speed, expressiveness, quality or voice match, and no original text per segment. Style and
  speed marks become fields of a segment and are not in its saved text.
- `speech_language` lets OmniVoice read when HolosTTS is not there, and `accent.choose` falls back to the voice's own
  accent. Both are silent for the request.
- `results.record` never raises, and writes the licence in use at that moment. `licence.joined` gives none when one source
  is Personal; `licence.check_file` refuses Personal speech in Commercial mode, by the file's tag first.
- One slot holds all generation (`start_exclusive`). The app sends work from its queue, where each kind of job has a
  `Maker` (`ui/queue/jobs.rs`); a job that was being made when the app closed waits under Paused. A later version's kinds
  are kept in the queue file by an older app. Since #533 the jobs of other programs wait in one order with the app's items,
  by the time they were added.
- `ui/normox.rs` (89 places) and `ui/marks.rs` (14) use `s.speak` directly, and `AppState` has one `normox`.
  `stress::target` takes the text as an argument already.
- Rune gives what the list needs without a patch: `virtual_rows` builds only the rows on the screen, `on_scroll_offset`
  reports the position, `Tx::scroll_center` brings a row by its key.
- The player plays one track at a time, and the queue's autoplay starts the next item when a track ends.

The interface follows the owner's mockup (`docs/superpowers/demo/owner-part-retakes/`) and the owner's answers in
https://github.com/tarpetos/mimvox/issues/530. Specs: `specs/result-parts`, `specs/part-retakes`, `specs/retake-saving` and
the changes to the three stress capabilities. ADR 0002 and ADR 0003 are in force; both hold here without a change. ADR 0004,
0005 and 0006 come from this design.

## Goals / Non-Goals

**Goals:**

- A **result** knows how it was made, so that one **part** can be made again to match the rest.
- **Takes** are safe: they survive a restart and a failed save, and no path marks Personal sound as licensed.
- One implementation of the rules, in the engine, which the app and the acceptance tests both use.
- Untouched **parts** keep their exact sound.

**Non-Goals:**

- A cut inside a **part**; other voices or models for one **part**; adding, deleting or moving **parts**.
- Actions in the HTTP API and MCP; Book, Design and Edit.
- Making old **results** openable, also where a queue item still has their settings.

## Decisions

### Diagrams

Containers, C4-inspired. New pieces are marked with a star.

```mermaid
flowchart LR
  user([User])
  other([Program or AI assistant])
  subgraph pc[The user's computer]
    app["Desktop app (Rust)<br/>Speak, parts view*, queue"]
    api["HTTP API and MCP (Rust)<br/>hides parts.*"]
    engine["Engine (Python)<br/>tts, results, parts*"]
    workers["Model workers<br/>OmniVoice, HolosTTS, RVC, ..."]
    outputs[("outputs/<br/>result files and records")]
    takes[("takes/*<br/>takes, choice, edits")]
    queue[("queue.json<br/>retake task*")]
  end
  user --> app
  other --> api
  app -- "tts.generate, parts.*, outputs.*" --> engine
  api -- "tts.generate, outputs.*" --> engine
  app --> queue
  engine --> workers
  engine --> outputs
  engine --> takes
```

Making **parts** again:

```mermaid
sequenceDiagram
  actor U as User
  participant V as Parts view
  participant Q as Queue
  participant P as parts.py
  participant T as tts.py
  participant D as takes/
  U->>V: change text, Make again
  V->>Q: add or extend the retake task
  Q->>P: parts.make(path, task, parts)
  P->>P: mode, licence, voice, settings
  P->>T: speak the pieces of each part
  loop each part
    T-->>P: sound, marked
    P->>D: take file, then state
    P-->>Q: parts.made
    Q->>Q: take the part off the task
    P-->>V: new take, chosen, not played
  end
  P-->>Q: parts.done
```

Saving:

```mermaid
sequenceDiagram
  actor U as User
  participant V as Parts view
  participant P as parts.py
  participant O as outputs/
  participant D as takes/
  U->>V: Save as a new result
  V->>V: ask when there are unmade edits
  V->>P: parts.save(path, output_format)
  P->>P: mode, licences of the chosen takes
  P->>O: new file with its tag
  P->>O: new record
  alt both are on disk
    P->>D: delete the takes of the first result
    P-->>V: the new result
  else one failed
    P->>O: remove the new file
    P-->>V: why; nothing else changed
  end
```

- The engine owns files and rules; the app owns what is on the screen and the order of work.
- The app never reads or writes `takes/` itself.
- Assumption: only one engine runs per data folder, as today.

### D1. The record says how each part was made

`results.record` gets two additions; `version` stays 1, and every field of today keeps its name and meaning.

- `settings`: `model` (the backend that spoke, `holos` included), `speed`, `expressiveness`, `quality`, `voice_match`,
  `accent`, `native_voice` and `converter`, all as used after every fallback.
- In each entry of `segments`: `original` (text with marks), `pieces` when Normox changed something, `style`, `speed`,
  `paragraph` (one ends after it), `samples` (`[from, to]` at 44.1 kHz), `voice` (the **voice fingerprint**) and
  `mark_added` when the engine repeated a mark (D2).

A **result** can be opened when it has `settings` and every segment has `original`. *Rejected: a second file beside the
record*, which can get lost alone. *Rejected: a list `parts` beside `segments`*, as the two could disagree.

### D2. Original texts are found by walking the spoken text after the cut

`segment_text` stays as it is. A new pure function `originals(pieces, segments)` walks the spoken text once and takes from
it the letters and signs of each segment, skipping white space and the marks that `marks.runs` took out. What lies between
the end of one segment and the end of the next is the text of the next, so no word is lost and a mark goes with the words
after it. Positions go back to the original text through `pieces`.

- `pieces` has the form that `text.normox` answers: `[{"text": "До реки "}, {"text": "пять километров", "was": "5 км"}]`.
  With `normox: true` the engine has them itself. The app sends them in a new optional field `spoken_pieces` of
  `tts.generate`, made from its marks. Without it, and with a `spoken` that differs, the spoken words are the original.
- A place that the cut goes through is recorded as its spoken words in both **parts**.
- When a style or speed acts on a segment whose slice has no such mark, the mark is put before it, with `mark_added`.
- The walk compares NFC text. If a segment is not found, the spoken words are recorded for the whole **result** and the log
  says so: the **result** still opens.

*Rejected: carrying positions through `segment_text`*, which joins, trims and re-cuts strings in many places. *Rejected: a
diff of the two texts*, which guesses.

### D3. The engine keeps takes in `<data>/takes/<stem of the result>/`

One WAV (44.1 kHz, 16 bit, tagged) for each **take**, and `state.json` with, per **part**, the **takes** (text, pieces,
segments, licence label or none, **voice fingerprint**, played, `made_for`), the chosen one and the **unmade edit**. It also
holds `created` of the record, so that another **result** with the same name never gets them.

- The state names files without their folder, so that it still fits after the data folder was moved.
- One writer: `parts.py`, under a lock per **result**, by a temporary file and a rename. The sound is written before the
  state names it; a file that the state does not name is removed at the next write.
- The app sends choice, played marks and edits with `parts.note`, edits a second after the last key and when the view
  closes, the app quits or a **part** is sent.
- `outputs.delete` removes the folder of a **result**. At start the engine removes folders whose record is gone, only after
  `outputs/` could be listed.

*Rejected: `outputs/`*, which users open and copy. *Rejected: `tmp/`*, emptied at each start. *Rejected: state in the app*,
since the engine has to refuse Personal **takes** (D7) and delete them with their **result**.

### D4. Six methods in a new module `parts.py`

| Method | Does |
| --- | --- |
| `parts.open` | Record, state, whether **takes** can be made and why not, whether the voice changed. Refuses with a reason. |
| `parts.make` | A job: makes the **parts** of one task. Events `parts.made`, `parts.skipped`, `parts.done`, `parts.error`. |
| `parts.note` | Choice, played marks, **unmade edits**. |
| `parts.delete_take` | Deletes one **take**; chooses the one before it when it was chosen. |
| `parts.play` | A WAV of one **take**, or of all **chosen takes** from a **part** on, with the time of each. |
| `parts.save` | The new **result** (D6). |

They are marked `internal` in `crates/api/openapi/methods.json`, so `POST /rpc` and MCP refuse them, as they do the
receivers' methods. `outputs.list` gets two fields for the card: `parts` (`ok`, or why not) and `takes` (how many **parts**
have new ones).

### D5. A retake task is a job kind of the queue that shortens as it goes

- New `Kind::Takes` with its `Maker` in `ui/parts/turn.rs`. `params` hold the path, a task id and the **parts** with their
  texts as sent. A second press while the item waits adds to its `params`; the item keeps its time and so its place in the
  order that it shares with the jobs of other programs.
- Each `parts.made` takes its **part** off `params`, so Stop, a failure or a restart leaves exactly what is missing.
- The engine writes the task id into the **take** (`made_for`) and skips a **part** that has one for this task. That closes
  the gap between the engine's write and the app's.
- `Maker` gets a flag for kinds that go on by themselves: such an item comes back as Waiting, not under Paused. `not_again`
  says to use **Open parts**.
- `_generate` is split: speaking a list of segments into marked chunks becomes a function that both callers use, with the
  lanes, the converters and the watermark unchanged. A retake is never `first`: the 16 steps of a first segment only serve
  a quick start of the sound.
- A changed text is cut by `segment_text(..., fixed=LATER_TOKENS)`: up to the size of a normal **part**, without the short
  first segments that streaming needs. An unchanged text keeps the cut it has.

*Rejected: one queue item for each **part***, which the owner did not want and which fills the list. *Rejected: `tts.generate`
with a flag*: its answer, events and saved file are all different.

### D6. Saving cuts in the middle of pauses and joins samples

- The first file is read as 44.1 kHz 16-bit samples: a WAV directly, any other format through its playback WAV. It is cut in
  the middle of each pause, at the places `samples` gives. Untouched neighbours are copied with the pause between them, as
  one piece, and nothing is scaled, so a WAV stays the same sample by sample. A few milliseconds by which a codec shifts
  the sound fall into silence.
- A **take** goes between the halves of the pauses that were around the first one. Nothing is marked again: every piece has
  its mark.
- Before cutting, the length of the file is compared with the record: exact for a WAV, within 100 ms for others. Else the
  file was changed after it was made, and nothing opens or saves.
- Saving runs under `aio.finish_or_stop`, as every saved result does since #533: a stop of the engine ends it or leaves
  nothing behind.
- `media.save_result` gets the tag of the joined licences. `results.record` gets the licence instead of reading the mode,
  and a strict form that raises. If the record cannot be written, the new file and its playback WAV are removed. The
  **takes** go last.

*Rejected: cutting at the rounded times of the record*, which can lose the first half millisecond of a word. *Rejected:
making a crossfade*: there is silence at every join.

### D7. The engine decides about licences, three times

| When | Check |
| --- | --- |
| `parts.open` | `licence.check_file` on the file; in Commercial mode also every **take** without a licence. |
| `parts.make` | The same, and `voices.check_commercial` and `backend.check_allowed`. The **take** records the licence in use. |
| `parts.save` | The same. The licence is `licence.joined` of the **chosen takes**; for an **original take** it is that of the first file. |

The reasons are `personal_file` and the new `personal_takes`. The app greys out from `outputs.list` and shows the engine's
sentence. A mode change restarts the engine: when it is ready again, an open view asks `parts.open` anew and closes if it is
refused. A running **retake task** holds the mode change back as a Design take does.

### D8. Nothing speaks in the place of what is missing

`parts.make` takes the backend by the recorded name and refuses when it, the converter or the native clip is not there or
not allowed. It does not go through `speech_language`, whose fallbacks fit a new text only. The **voice fingerprint** is a
short hash of the reference clip that spoke and of the trained model, cached by path, size and time. When it differs from
the recorded one, `parts.open` says so. *Rejected: `trained_at`*: replacing the sample does not change it, and moving the
data folder must not count as a change.

### D9. The engine builds the track, so the player stays as it is

Play all and Play from here ask `parts.play` for one WAV in `tmp/play` and play it as one track. The list shows the **part**
at the player's position from the times in the answer, and a **take** counts as played when the position reaches it. So
Loop, seeking and the queue's autoplay work by their own rules, and nothing can start between two **parts**. With no
**changed part** the file of the **result** itself plays from an offset. *Rejected: a playlist of parts in the player*, which
needs new rules for autoplay, Loop and the live track.

### D10. The parts view is its own module, and tools act on the edited text box

- `ui/parts.rs` with `parts/view.rs`, `parts/scale.rs` and `parts/turn.rs`. `speak::view` shows it in place of the text
  panel when `s.parts.open` is set; `Ctrl/Cmd+Enter` and Generate do nothing then.
- A struct `TextBox` holds a `TextEdit`, its Normox places and its open menu. Speak has one, and the open **part** has one.
  `AppState::text_box()` gives the one on the screen with its language, model and stress reading: Style's for Speak, the
  **result**'s for a **part**. `normox.rs`, `marks.rs` and the **stress button** read it instead of `s.speak`. Only Speak's
  box is saved to `speak-text.txt`.
- This refactoring comes first and changes no behaviour: the tests of Speak pass before and after it.

*Rejected: putting the text of a **part** into `s.speak.text` while the view is open*. It is less work, but one missed place
overwrites the user's saved text.

### D11. The list and its scale

Rows are `virtual_rows` keyed by the number of the **part**. The scale is an element of its own beside a viewport without a
bar: `on_scroll_offset` moves its thumb, dragging sets the offset, and a mark brings its row by key. All closed rows have
one height, so the place of a mark follows from its number and the height of the open row. Marks nearer than 4 px are drawn
as one. Marks are not in the Tab order; the counts and the list reach the same places.

### D12. Acceptance tests run the real rules on a fake voice

The driver's fake engine answers `parts.*`, `outputs.*` and the record of `tts.generate` with the engine's own `parts.py`
and `results.py`, and fakes only the speech: a tone whose length and pitch follow from the text. So the scenarios check the
rules that ship, for the app and for files alike, and a scenario can compare sound. It needs the engine's Python (`uv`, test
group), which `engine_forms.py` uses already. *Rejected: a second implementation in the fake engine*, which would only test
itself. This part stays in the fork.

## Risks / Trade-offs

- [A model reads the same text the same way after a worker restart, as torch starts from a fixed seed] → check each model by
  running it twice before the PR; if one repeats itself, give `parts.make` a seed from the **take**.
- [A **take** differs in pace or loudness from its neighbours] → listen before the PR, in Russian and English, with a trained
  and an untrained voice. The same holds between the **parts** of any **result** today.
- [The walk of D2 fails on an odd text] → a property test over random texts, marks and scripts, and the fallback to spoken
  words.
- [The refactoring of D10 breaks Speak] → it is a step of its own, without a change of behaviour, reviewed before anything
  builds on it.
- [Codecs shift or pad the sound] → a test for each format of `formats.list` that cuts and joins; formats that fail the
  length check open with the reason.
- [`takes/` grows] → it is deleted on save, with the **result** and for lost **results**; `docs/usage.md` names it.
- [Large records slow down `outputs.list`, which reads each one] → measure with 50 **results** of 1,000 **parts**.
- [In Commercial mode, Personal **takes** are deleted one by one in Personal mode] → accepted for the first version.
- [Large PR] → the owner asked for one; commits follow the task groups so that each can be read alone.

## Migration Plan

- Nothing is converted. Older **results** stay closed with the reason; the first start makes `takes/` when it is needed.
- Going back to an older version: it lists and plays the new **results**, keeps the queue items it does not know and ignores
  `takes/`, which the next start of a new version cleans.
- The Windows uninstaller's list and the data folder's tree in `docs/usage.md` get `takes/`.
- Upstream: one PR from `upstream/master` with code, texts, docs and unit tests. The fork keeps `openspec/`, `glossary/`,
  `adr/`, `acceptance-tests/` and `docs/superpowers/`.

## Open Questions

- None that blocks. In-force ADRs need no change: ADR 0003 covers stress marks in a **part** because the engine reads its
  text in the same way, and ADR 0002 holds with the extension of D12.
