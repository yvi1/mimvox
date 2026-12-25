## Context

`tts.generate` (`engine/src/mimvox_engine/tts.py`) takes `text` and, for places that Normox only highlights, `spoken`. It
cuts the spoken text with `segment_text`, makes every segment on its own in `_generate`, joins them with pauses of 200 or
480 ms and saves one file with `media.save_result`. `results.record` writes the **result record** beside it: the voice, the
language and `segments[{start, end, text}]` with the spoken words. The sound of single segments is in `<data>/tmp`, which
is emptied at every engine start.

Read in the code at `322a18ac`, checked again at `afadc207`, and deciding for this design:

- The record has no model, speed, expressiveness, quality or voice match, and no original text per segment. Style and
  speed marks become fields of a segment and are not in its saved text.
- `outputs.play` finds the playback WAV of a lossy **result** in `tmp/play` by the stem alone, so files of the same name in two
  folders share it. `media.save_result` looks for a free name only for its own extension, and keeps a WAV when the encoder
  fails. Requests of the app are handled side by side, and can overtake each other.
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
- Rune gives what the list needs without a patch: `virtual_rows` builds the rows on the screen and two screens on each side,
  `on_scroll_offset` reports the position, `Tx::scroll_center` brings a row by its key.
- The player plays one track at a time, and the queue's autoplay starts the next item when a track ends.

The interface follows the owner's mockup (`docs/superpowers/demo/owner-part-retakes/`) and the owner's answers in
https://github.com/tarpetos/mimvox/issues/530. Specs: `specs/result-parts`, `specs/part-retakes`, `specs/retake-saving` and
the changes to the three stress capabilities. ADR 0002 and ADR 0003 are in force; both hold here without a change. ADR 0004,
0005 and 0006 come from this design. The decisions below were corrected after two rounds of a Codex review on 2026-12-25.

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
  Q->>Q: write queue.json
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
  P->>O: new file under a temporary name, with its tag
  P->>O: new record
  P->>O: the file gets its name
  alt both are on disk
    P->>D: delete the takes of the first result
    P-->>V: the new result
  else one failed
    P->>O: remove what was written
    P-->>V: why; nothing else changed
  end
```

- The engine owns files and rules; the app owns what is on the screen and the order of work.
- The app never reads or writes `takes/` itself.
- Assumption: only one engine runs per data folder, as today.

### D1. The record says how each part was made

`results.record` gets these additions; `version` stays 1, and every field of today keeps its name and meaning.

- `settings`: `model` (the backend that spoke, `holos` included), `speed`, `expressiveness`, `quality`, `voice_match`,
  `accent`, `native_voice` (the clip that spoke, not "auto") and `converter`, all as used after every fallback.
- `sha256` of the **result**'s file. It tells whether the file is still the one that the record describes, and it is the
  identity of the **result** in every request of D4. A path alone can name another file later.
- In each entry of `segments`: `original` (text with marks), `pieces` when Normox changed something, `style`, `speed`,
  `paragraph` (one ends after it), `samples` (`[from, to]` at 44.1 kHz), `voice` (the **voice fingerprint**), `mark_added`
  when the engine repeated a mark (D2) and `licence` when the **part** was made under another licence than the file as a
  whole (D7).
- `remade` in a **result** that saving made: how many **parts** were made again, for its card.

A **result** can be opened when it has `settings` and every segment has `original`. *Rejected: a second file beside the
record*, which can get lost alone. *Rejected: a list `parts` beside `segments`*, as the two could disagree. *Rejected: comparing
the length of the file with the record*: another file can be as long.

### D2. Original texts are found by walking the spoken text after the cut

`segment_text` stays as it is. A new pure function `originals(pieces, segments)` walks the NFC text that was cut and finds the
letters and signs of each segment in it, in order. Everything between the end of one segment and the end of the next is the
text of the next one, and what follows the last segment belongs to the last. So nothing of the text is lost.

- In the text but not in a segment can be: white space, style and speed marks, marks that the model does not read, and a
  run of signs without a letter before a mark (`🙂 [whisper]`), which `marks.runs` drops. The walk passes over exactly these.
  Such a sign can also have been spoken (`— [fast] — слово`): the walk takes it as spoken first, and goes back when it cannot
  go on. Sound marks are compared without their case, as `[LAUGH]` is spoken from `[laugh]`.
- Positions go back to the original text through `pieces`, which has the form that `text.normox` answers:
  `[{"text": "До реки "}, {"text": "пять километров", "was": "5 км"}]`. With `normox: true` the engine has them itself. The app
  sends them in a new optional field `spoken_pieces` of `tts.generate`, made from its marks.
- Two cases have no original text and are written into the spec: a place that the cut goes through is recorded as its
  spoken words in both **parts**, and a program that sends `spoken` without `spoken_pieces` gets its spoken words as the text.
- The first spoken word of a slice decides about an added mark. When the slice, cut on its own, gives this word another style or
  speed than its segment has, the missing marks are put before it, with `mark_added`. Marks further on in the slice stay: when a
  long sentence begins with `[slow]` and has it again before its last word, its second **part** gets the added mark and
  keeps the user's.
- A slice is never given up for spoken words. That each one, cut on its own, gives the letters, the style and the speed of its
  segment is a property test; a trial of this rule on 182,000 **parts** of random texts, cut by the engine, found none that
  fails. Should the walk lose its place all the same, it guesses nothing: the sound is saved as always, the record gets no
  `original`, so that the **result** does not open, as one without a record, and the log says where.

*Rejected: carrying positions through `segment_text`*, which joins, trims and re-cuts strings in many places. *Rejected: a
diff of the two texts*, which guesses.

### D3. The engine keeps takes in `<data>/takes/<stem of the result>/`

One WAV (44.1 kHz, 16 bit, tagged) for each **take**, and `state.json` with the `sha256` of the **result** and, per **part**,
the **takes** (text, pieces, segments, licence label or none, **voice fingerprint**, played, `sha256` of the WAV), the chosen
one, the **unmade edit**, and the ids of what was sent and answered (D5).

- The state names files without their folder, so that it still fits after the data folder was moved. A folder whose
  `sha256` is not the one in the record belongs to an older **result** of the same name and is deleted.
- One writer: `parts.py`, under a lock per **result**, by a temporary file and a rename. The sound is written before the
  state names it; a file that the state does not name is removed at the next write.
- The app has one outbox per **result**. It sends one change at a time, in the order of the user's actions, and the next one
  after the answer. A note holds the whole **unmade edit** or choice of a **part**, not a step, so sending it again after a
  restart of the engine does no harm.
- An edit goes into the outbox a second after the last key. Choosing, deleting, sending and saving end that wait: they
  put the edit before themselves, or drop it when the action does away with it. So no late edit comes back.
- `parts.note` works in every mode and for a **result** that does not open: it holds no sound. A change of the mode, a move of
  the data folder and quitting wait until the outbox is empty and no **result** is being saved; quitting waits at most two
  seconds. While no engine runs, nothing waits for it: the outbox goes on with the next engine.
- While no engine runs, and when the app quits, changes without an answer are written to `parts-unsent.json` beside
  `queue.json`. The next start sends them before anything else for that **result** and then deletes the file. To send one twice
  does no harm, and deleting a **take** that is gone is no error. A change for a **result** that is gone or another one now is
  dropped. A crash can lose the last second of typing.
- `outputs.delete` removes the folder of a **result**, under its lock. At start, and only after `outputs/` could be listed, the
  engine removes the folders whose file or record is gone and finishes a save that was cut off (D6).

*Rejected: `outputs/`*, which users open and copy. *Rejected: `tmp/`*, emptied at each start. *Rejected: state in the app*,
since the engine has to refuse Personal **takes** (D7) and delete them with their **result**. *Rejected: numbers on the
changes*, so that the engine drops the late ones: it would drop an edit that saving overtook.

### D4. Six methods in a new module `parts.py`

| Method | Does |
| --- | --- |
| `parts.open` | Record, state, whether **takes** can be made and why not, whether the voice changed. Refuses with a reason. |
| `parts.make` | A job: makes the **parts** of one task. Events `parts.made`, `parts.skipped`, `parts.done`, `parts.error`. |
| `parts.note` | Choice, played marks, **unmade edits**. |
| `parts.delete_take` | Deletes one **take**; chooses the one before it when it was chosen. |
| `parts.play` | A WAV of one **take**, or of all **chosen takes** from a **part** on, with the time of each. |
| `parts.save` | The new **result** (D6). |

They are marked `internal` in `crates/api/openapi/methods.json`, so `POST /rpc` and MCP refuse them, as they do the receivers'
methods. Every request names the path and the `sha256` of the **result**, and is refused with `result_gone` or `result_changed`
when these do not fit. The app has the `sha256` from the record of the **result** that it shows: `outputs.list`, `tts.done` and
`parts.save` give it, and the row of a **retake task** keeps it (D5). It is never worked out from the file when the user
presses, as another **result** can have the name by then.

The events of `parts.make` do reach other programs through `GET /events`, as those of every job of the app do. They hold the
path of the **result**, the numbers of **parts** and **takes** and a reason, never a text or the path of a **take**; the folder
`takes/` is not served.

`outputs.list` gets four fields for the card: `sha256`, `parts` (`ok`, or why not), `takes` (how many **parts** have new ones)
and `remade`. `tts.done` brings the first two, and every answer and event of `parts.*` brings `parts` and `takes`. The app puts
them on a card that it shows already, which `history::apply` does not do today, and after a change of the mode it asks again for
as many **results** as it had loaded. The Personal label of a saved **result** comes from the answer of `parts.save`, not from
the mode.

`outputs.delete` emits a new event `outputs.deleted` with the paths that are gone, whoever asked for it. The app then closes the
view of this **result**, stops its **retake task**, takes the waiting one out of the queue, also while the queue is paused, and
drops its outbox. Files that were removed in a file manager show at the next request for them, or at the next start.
*Rejected: asking for the open **result** again and again*, which reads files for nothing.

### D5. A retake task is a job kind of the queue that shortens as it goes

- New `Kind::Takes` with its `Maker` in `ui/parts/turn.rs`. `params` hold the `sha256` of the **result** and the **parts** that
  are still to be made, each with its text as sent and an id of its own. A second press while the item waits adds to its
  `params`; the item keeps its time and so its place in the order that it shares with the jobs of other programs.
- The queue on disk goes first. `parts.make` is sent only when `queue.json` holds the task as it is sent, and `parts.save` only
  when it holds no task of this **result** any more. Today the queue starts an item first and is written in the background
  after; a **retake task** waits these milliseconds. When the queue cannot be written, the task fails with the reason and its
  **parts** are ticked again, and saving says why it did not start. So whenever the app ends, a request that reached the engine
  is on disk, and none comes back after saving has deleted the answers to it.
- What the row shows stays when `params` shrink: `about` holds the name and the `sha256` of the **result**, all **parts** that
  were sent and how many. The path is in `source` and in `params.path`, which a move of the data folder changes already.
- Each `parts.made` or `parts.skipped` takes its **part** off `params`, so Stop, a failure or a restart leaves exactly what is
  missing.
- The state keeps each id with its answer, **take** or reason, as long as the folder is there. `parts.make` gives the same
  answer again for an id that it knows, also when the user deleted the **take** since. This closes the gap between the engine's
  write and the app's. A new press has a new id, so the same **part** can be sent again while the rest of its task waits.
- Before each write `parts.make` looks, under the lock of the **result**, whether file and record are still there and still have
  the `sha256` of the request; the file is hashed again only when its size or time is another one. If not, it writes nothing
  and ends with `result_gone` or `result_changed`, whoever did it; the app then closes the view and takes the item out.
- `Maker` gets a flag for kinds that go on by themselves: such an item comes back as Waiting, not under Paused. What it says
  about Try again becomes one of three: offered, refused with a reason, or not shown. A **retake task** shows **Open parts**.
- `_generate` is split: speaking a list of segments into marked chunks becomes a function that both callers use, with the
  lanes, the converters and the watermark unchanged. A retake is never `first`: the 16 steps of a first segment only serve
  a quick start of the sound.
- An unchanged text is spoken from the record and keeps its cut. A changed one is cut by `segment_text(...,
  fixed=LATER_TOKENS)`: whole up to the size of a later **part**, without the short first piece that Speak makes to start
  playing sooner. The user chose this over Speak's own cut: the rhythm stays nearer to that of the **original take**. Speak cuts
  only where there is a space, so a text without spaces, as in Chinese or Japanese, stays one piece however long it is. That
  holds here too.

*Rejected: one queue item for each **part***, which the owner did not want and which fills the list. *Rejected: `tts.generate`
with a flag*: its answer, events and saved file are all different. *Rejected: the id of the task in the **take***: it takes a
second press for a repeated one, and is lost with a deleted **take**. *Rejected: keeping the answers after saving*: nothing
would tell when they can go.

### D6. Saving cuts in the middle of pauses and joins samples

What it joins:

- Each source is read once and used as read. The file of the **result** is copied to a folder of its own in `tmp/`; the copy has
  to fit `sha256`, and a lossy one is decoded from this copy, never taken from `tmp/play`. The **takes** are compared with
  theirs in the same way. A **take** that does not fit is named, and can only be deleted.
- The sound is 44.1 kHz with 16 bit. It is cut in the middle of each pause, at the places `samples` gives. Untouched neighbours
  are copied with the pause between them, as one piece, and nothing is scaled, so a WAV stays the same sample by sample. The
  last **part** goes to the end of the sound: a decoder can move it by some milliseconds.
- A **take** goes between the halves of the pauses that were around the first one. Nothing is marked again: every piece has
  its mark.
- The new text is that of the pieces. A mark with `mark_added` is left out only behind the piece that it was cut from; behind
  another **take** it stays, or a whispered **part** would lose its whisper. A **take** without a mark in the middle of a
  whispered sentence cannot be told in the joined text; the text of the **part** does tell it.

How it gets on disk (`media.save_result` is split for this into making the file and giving it its name):

1. A name is taken that no file has under any extension, no record and no playback WAV, and it is held for this **result** until
   its record is there; `state.json` notes it. Speak and Edit take their names in the same way: two **results** of one second
   could share one before.
2. The file is made under a temporary name in the chosen format, with the tag of the joined licences. For **parts** there is no
   fallback to WAV: when the encoder fails, the app says so and the **takes** stay. The user chose this.
3. The record is written, strictly, with its `licence` and `sha256`.
4. The file gets its name. This one rename makes the **result**: a record without a file is not listed.
5. The **takes** are deleted.

One lock for all of `outputs/` covers taking a name, steps 3 to 5 as a whole, and `outputs.delete`. So a delete comes before the
new **result** is there or removes all of it, and never only its record. Who needs the lock of a **result** too takes that one
first.

An error or a cancel before step 4 removes what was written; saving runs under `aio.finish_or_stop`. After a kill, the next
start reads the note: when the file is in place and fits the `sha256` of its record, it does step 5; else it removes the record
and the temporary file, and the **takes** stay. A file of that name that does not fit is another one and is left alone.

`parts.play`, `parts.delete_take` and `parts.save` take the lock of the **result**, so each sees one state. *Rejected: cutting
at the rounded times of the record*, which can lose the first half millisecond of a word. *Rejected: making a crossfade*: there
is silence at every join.

### D7. The engine decides about licences, three times

| When | Check |
| --- | --- |
| `parts.open` | `licence.check_file` on the file; in Commercial mode also every **take** without a licence, chosen or not. |
| `parts.make` | The same, and `voices.check_commercial` and `backend.check_allowed`. The **take** records the licence in use. |
| `parts.save` | That of `parts.open`, not that of `parts.make`: saving speaks nothing, so a missing voice or model does not matter. |

The licence of the new **result** is `licence.joined` of the **chosen takes**. For an **original take** it is the `licence` of
its segment, and that of the first file when it has none. The new record keeps the licence of each **part** when they differ.
Otherwise a **part** made under one licence would carry the other one on after the **part** that brought it was replaced.

The reasons are `personal_file` and the new `personal_takes`. The app greys out from `outputs.list` and shows the engine's
sentence. A mode change restarts the engine: when it is ready again, an open view asks `parts.open` anew and closes if it is
refused. A running **retake task** holds the mode change back as a Design take does.

### D8. Nothing speaks in the place of what is missing

`parts.make` takes the backend by the recorded name and refuses when it, the converter or the native clip is not there or
not allowed. It looks for the native clip by its recorded name first, since `accent.pick_native` takes another one silently.
It does not go through `speech_language`, whose fallbacks fit a new text only.

The **voice fingerprint** is a short hash of everything the voice went in by: the user's clip, always, since it speaks, gives
the timbre to the zero-shot converter, or gives the pitch to which RVC moves a native clip; the native clip, when that one
spoke; the trained model and its index, when RVC converted. A model or a native clip that was there but not used does not count.
Each file is hashed once and cached by path, size and time. When the fingerprint differs from the recorded one, `parts.open`
says so. *Rejected: `trained_at`*: replacing the sample does not change it, and moving the data folder must not count as a
change.

### D9. The engine builds the track, so the player stays as it is

Play all and Play from here ask `parts.play` for one WAV in `tmp/play` with the **parts** of this run and nothing else, and play
it as one track. So Loop repeats the run, the seek bar cannot leave it, and nothing can start between two **parts**. Only Play
all without a **changed part** needs no WAV of its own: it plays the file of the **result**.

- The list shows the **part** at the player's position, from the times in the answer.
- A **take** counts as played when the player plays inside it. Dragging the seek bar over it, or a pause there, does not count.
- While the answer is on its way, `listen::held` holds the queue's autoplay, as it does for a chapter. An answer that comes
  after another choice, a deletion or the end of the view is dropped.
- Deleting a **take** stops a track that has it.
- The last track of `parts.play` is deleted when the next one is made.

*Rejected: a playlist of parts in the player*, which needs new rules for autoplay, Loop and the live track. *Rejected: an offset
into the whole track*: Loop starts at its beginning.

### D10. The parts view is its own module, and tools act on the edited text box

- `ui/parts.rs` with `parts/view.rs`, `parts/scale.rs` and `parts/turn.rs`. `speak::view` shows it in place of the text
  panel when `s.parts.open` is set; `Ctrl/Cmd+Enter` and Generate do nothing then.
- A struct `TextBox` holds a `TextEdit`, its Normox places and its open menu. Speak has one, and the open **part** has one.
  `AppState::text_box()` gives the one on the screen with its language, model and stress reading: Style's for Speak, the
  **result**'s for a **part**. `normox.rs`, `marks.rs` and the **stress button** read it instead of `s.speak`. Only Speak's
  box is saved to `speak-text.txt`.
- A `TextBox` also has its own open request to Normox. An answer goes to the box that asked, also when another one is on the
  screen, and is dropped when that box is gone. A Generate that waits for Normox when the view opens goes on: the user
  pressed it before.
- While the view is open, `speak::settle` does not ask for the language of Speak's text, which it does after each restart of the
  engine.
- The mirror of the engine's capital rule (ADR 0003) learns that a new piece begins where a mark changes the style or the speed:
  in `[slow] МінОборони` the engine reads the inner capital as a stress, the app does not. A mark that repeats what is in force
  in its sentence begins none, nor does one that the model does not use, which `marks::reader` knows. Speak and the open
  **part** share this code. The shared cases get texts of each kind.
- This refactoring comes first and changes no behaviour: the tests of Speak pass before and after it.

*Rejected: putting the text of a **part** into `s.speak.text` while the view is open*. It is less work, but one missed place
overwrites the user's saved text.

### D11. The list and its scale

Rows are `virtual_rows` keyed by the number of the **part**, with Rune's usual reserve of two viewports on each side. That
reserve is what Tab and a screen reader go on into, so it stays; a row that has the focus is kept too. With 1,000 **parts** some
tens of rows are built. The scale is an element of its own beside a viewport without a bar: `on_scroll_offset` moves its thumb,
dragging sets the offset, and a mark brings its row by key. All closed rows have one height, so the place of a mark follows from
its number and the height of the open row; when an open row is closed outside the screen, its height is set back at once. Marks
nearer than 4 px are drawn as one. Marks are not in the Tab order; the counts and the list reach the same places.

### D12. Acceptance tests run the real rules on a fake voice

The driver's fake engine hands `tts.generate`, `parts.*`, `outputs.*` and `text.normox` to the engine's own handlers, so
`_generate` chooses the settings and `results.py` writes the record. Only what needs a model is replaced, at the edge of the
engine: the speech backend is a tone whose length and pitch follow from the text, the converters copy, and Normox's model is a
small table ("5 км" is "пять километров"). So the scenarios check the rules that ship, for the app and for files alike, and a
scenario can compare sound. It needs the engine's Python (`uv`, test group), which `engine_forms.py` uses already; the modules
import without a GPU and without models.

The driver opens no sound device today. It gets an `audio` module of its own with the interface of the app's, on a clock that
the scenario moves, and settles the player, Results and the queue as the app does. *Rejected: a second implementation in the
fake engine*, which would only test itself. This part stays in the fork.

## Risks / Trade-offs

- [A model reads the same text the same way after a worker restart, as torch starts from a fixed seed] → check each model by
  running it twice before the PR; if one repeats itself, give `parts.make` a seed from the **take**.
- [A **take** differs in pace or loudness from its neighbours] → listen before the PR, in Russian and English, with a trained
  and an untrained voice. The same holds between the **parts** of any **result** today.
- [The walk of D2 loses its place in an odd text] → a property test over random texts, marks and scripts; the sound is saved in
  any case, and the **result** stays closed instead of showing a text that the user did not write.
- [The refactoring of D10 breaks Speak] → it is a step of its own, without a change of behaviour, reviewed before anything
  builds on it.
- [Codecs shift or pad the sound] → a test for each format of `formats.list` that cuts and joins a sound with a clear end, once
  freshly decoded and once after it was played.
- [A tag editor changes the file of a **result**, so that `sha256` does not fit] → it does not open, with the reason. Accepted:
  the engine cannot tell this from another sound.
- [The change of names and saving in `media.save_result` touches Speak and Edit] → their tests stay as they are, and get one for
  two **results** in one second.
- [Other programs see `outputs.deleted` and the new fields] → they are additions, and no field of today changes; they are in
  `docs/protocol/` and the changelog.
- [A long run needs much memory, as the player loads a whole track] → the same as playing a long **result** today; measured with
  1,000 **parts**.
- [`takes/` grows] → it is deleted on save, with the **result** and for lost **results**; `docs/usage.md` names it.
- [Large records slow down `outputs.list`, which reads each one] → measure with 50 **results** of 1,000 **parts**.
- [In Commercial mode, Personal **takes** are deleted one by one in Personal mode] → accepted for the first version.
- [Large PR] → the owner asked for one; commits follow the task groups so that each can be read alone.

## Migration Plan

- Nothing is converted. Older **results** stay closed with the reason; the first start makes `takes/` when it is needed.
- Going back to an older version: it lists and plays the new **results**, keeps the queue items it does not know and ignores
  `takes/`, which the next start of a new version cleans.
- The Windows uninstaller's list and the data folder's tree in `docs/usage.md` get `takes/` and `parts-unsent.json`.
- Upstream: one PR from `upstream/master` with code, texts, docs and unit tests. The fork keeps `openspec/`, `glossary/`,
  `adr/`, `acceptance-tests/` and `docs/superpowers/`.

## Open Questions

- None that blocks. In-force ADRs need no change: ADR 0003 covers stress marks in a **part** because the engine reads its
  text in the same way, and D10 brings the mirror nearer to it; ADR 0002 holds with the extension of D12.
