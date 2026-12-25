# Council Notes: proposal.md

## Author Summary

The draft turned the input, the owner's answers and the four grill-me decisions into three new capabilities
(`result-parts`, `part-retakes`, `retake-saving`) and three modified stress capabilities. It added `retake-saving` because
saving can be tested on its own, and "enough to tell later that the voice changed" to what a result records.

## Reviewer Challenges

- Blocking: a result that is already open when the mode changes to Commercial, and that the engine must refuse too.
- Blocking: a save that fails must not delete the takes; the engine only logs a record it could not write.
- Licence: takes did not record their licence; the new result's licence would come from the current mode, as today's code
  does; the reason given for the refusal contradicted the rule for joined licences; a licensed result can lose its
  commercial use through one Personal take, without a word.
- Record: paragraph ends and Normox's places cannot be read back later; "model" was ambiguous between chosen and used;
  a style mark is only in the first of several parts.
- Undecided: restart in mid-task, Try again beside ticked parts, which text a task uses, deleting the chosen take,
  deleting a result while its task runs, a file changed after it was made, Ctrl/Cmd+Enter with the text hidden, autoplay
  and Loop, tools that follow Style instead of the result, a voice that Commercial mode refuses.
- `stress-hint`: removing the hint and the action line rested on a misreading of the mockup.
- `result-parts` described states that exist only through `part-retakes`.
- 14 minor points: automatic ticks, "played" undefined, hundreds of parts, details of the mockup, wording, length, Impact.

## Resolutions

- Accepted: both blocking findings; the licence per take and from the sound; the reason for the refusal; the record;
  results settings as really used and no silent fallback; the interrupted task; the lock and the text of a task; the
  changed file; the hidden text; autoplay; tools by the result; the refused voice; the split of the capabilities; "make
  it in its place" in Why; shorter Impact.
- Accepted: the hint and the action line stay, by the language of the result.
- Accepted, owner's answer of 2026-12-25 14:45 UTC: takes have a delete button; after deleting the chosen take the one
  before it is chosen (the reviewer proposed the newest); with a part open the button says **Play from here** and starts
  one part before it. The owner also confirmed takes on disk with their licence.
- Decided by the main agent, as the owner's answer does not say: deleting a take asks in its row, as the trash buttons of
  the app do.
- Rejected: a warning before making Personal takes of a licensed result. The app warns nowhere before something is made
  in Personal mode, and neither owner nor user asked for it.
- Rejected: "part scale" as a term; plain words do.
- Deferred to specs: when a take counts as played, Loop, Try again on the row, Open parts on a row whose result does not
  open, a part with nothing to say, near marks on the scale, the progress line, the note on the new card.
- Deferred to design: how a cut finds its original text, where a mark shows when it acts on several parts, the voice
  state per part, takes whose result is gone, quality of a new take of the first part, `internal` methods, by-ear checks.

## Remaining Risks

- Whether every model reads the same text differently a second time was not checked.
- In Commercial mode the user is sent to Personal mode to delete Personal takes, one by one.
- The change is large for one PR: record, takes on disk, queue kind, second text box for Normox and Marks, scale.
