# retake-saving

## ADDED Requirements

### Requirement: Saving joins the chosen takes into a new result
**Save as a new result** SHALL join the **chosen take** of every **part** in order, with the pause that followed the **part**
in the first **result** and none after the last one. The sound of an **original take** SHALL be cut from the file of the
**result** itself without a change to it. A file of a **result** or a **take** that is not the one Mimvox made SHALL NOT be used;
the app SHALL say which **part** it is. The new **result** SHALL have the format that **Save as** in Results names and SHALL NOT
take the name of another **result**. The file of the first **result** SHALL NOT change.

The scenarios of this capability use this **result** unless they say otherwise. It is Russian, was made in Personal mode
as a WAV file, its **parts view** is open, and its **parts** are:

| part | text                                | sound | pause after it |
| ---- | ----------------------------------- | ----- | -------------- |
| 1    | Утром на старых дверях висел замок. | 2.0 s | 200 ms         |
| 2    | Рядом стоял воз.                    | 3.0 s | 480 ms         |
| 3    | Потом пошёл дождь.                  | 1.5 s | none           |

A paragraph ends after part 2.

#### Scenario: A longer take moves what follows

```gherkin
Given part 2 has a new take of 4.0 s
When the user saves the parts as a new result
Then the new result has these parts
  | part | start  | end    |
  | 1    | 0.0 s  | 2.0 s  |
  | 2    | 2.2 s  | 6.2 s  |
  | 3    | 6.68 s | 8.18 s |
```

#### Scenario: Untouched parts keep their sound

```gherkin
Given part 2 has a new take
When the user saves the parts as a new result
Then the sound of parts 1 and 3 in the new file is the same, sample by sample, as in the first one
```

#### Scenario: The first result stays as it is

```gherkin
Given part 2 has a new take
When the user saves the parts as a new result
Then the file and the record of the first result are unchanged
```

#### Scenario: The format is the one in Results

```gherkin
Given part 2 has a new take
And Save as in Results is "MP3"
When the user saves the parts as a new result
Then the new result is an MP3 file
```

#### Scenario: The sound comes from the result's own file

```gherkin
Given a result saved as MP3 whose part 2 has a new take
And an MP3 file with the same name and another sound is in a folder inside the results folder
And after a new start of the engine a program played that other file first
When the user opens the parts of the result and saves them as a new result
Then part 1 of the new file sounds as in the first result
```

#### Scenario: A take whose file was replaced

```gherkin
Given part 2 has a new take
And the file of the take was replaced by another sound of the same length
When the user saves the parts as a new result
Then the app says that the take of part 2 was changed
And Results has no new result
```

### Requirement: The new result has a full record of its own
The new **result** SHALL record everything that a **result** made by Generate records, so that it can be opened as **parts**,
exported with subtitles and made into a video. Each piece of a **take** that Speak cut in several SHALL be a **part** there.
Its text SHALL be the original texts of the **chosen takes**, with the paragraphs of the first **result**. A mark that was
repeated for a cut sentence SHALL be left out only where the text before it still gives the same style and speed. Its card SHALL say how many **parts** were made again.

#### Scenario: The new result can be opened as parts

```gherkin
Given part 1 has a new take with the text "Утром на старых дверях висел замо́к."
When the user saves the parts as a new result
And the user opens the parts of the new result
Then part 1 holds "Утром на старых дверях висел замо́к." and has only its original take
```

#### Scenario: The text of the new result

```gherkin
Given part 1 has a new take with the text "Утром на старых дверях висел замо́к."
When the user saves the parts as a new result
Then the text of the new result is "Утром на старых дверях висел замо́к. Рядом стоял воз.", a new paragraph, "Потом пошёл дождь."
```

#### Scenario: A repeated mark stays where it is needed

```gherkin
Given a result whose parts 1 and 2 are one whispered sentence that was cut
And part 1 has a new take with the text "Все уже спят."
When the user saves the parts as a new result
Then the text of the new result has "[whisper]" before the text of part 2
```

#### Scenario: A repeated mark goes where nothing changed

```gherkin
Given a result whose parts 1 and 2 are one whispered sentence that was cut
And part 3 has a new take
When the user saves the parts as a new result
Then the text of the new result has "[whisper]" once
```

#### Scenario: The pieces of a long take are parts

```gherkin
Given part 3 has a new take that Speak cut in 2 pieces
When the user saves the parts as a new result
Then the new result has 4 parts
```

#### Scenario: Subtitles fit the new sound

```gherkin
Given part 2 has a new take of 4.0 s
And the parts were saved as a new result
When the user exports subtitles of the new result
Then the line "Потом пошёл дождь." starts at 6.68 s
```

#### Scenario: The voice changed between the parts

```gherkin
Given the voice was trained again after the result was made
And part 2 has a new take
When the user saves the parts as a new result
And the user opens the parts of the new result
Then the view says that new takes can sound different
```

### Requirement: The licence of the new result comes from its sound
The licence of the new **result** SHALL be the licences of all its **chosen takes** together, and none when one of them was
made without a licence, whatever the mode is when it is saved. The tag of the file, the record and the card SHALL agree. Each
**part** SHALL keep the licence it was made under, also when the new **result** is opened and saved again.

#### Scenario Outline: The licences of the takes decide

```gherkin
Given a result made <first>
And part 2 has a chosen take made <take>
And the app is in <mode> mode
When the user saves the parts as a new result
Then the new result is <new>

Examples:
  | first                     | take                      | mode       | new                                          |
  | without a licence         | without a licence         | Personal   | a Personal result                            |
  | under licence MVX-0427193 | under licence MVX-0427193 | Commercial | licensed by MVX-0427193                      |
  | under licence MVX-0427193 | under licence MVX-0427193 | Personal   | licensed by MVX-0427193                      |
  | under licence MVX-0427193 | without a licence         | Personal   | a Personal result                            |
  | under licence MVX-0000011 | under licence MVX-0427193 | Commercial | licensed by MVX-0000011 and MVX-0427193       |
```

#### Scenario: A licence goes with the last part that was made under it

```gherkin
Given a result licensed by MVX-0000011 and MVX-0427193
And only its part 2 was made under licence MVX-0427193
And part 2 has a chosen take made under licence MVX-0000011
When the user saves the parts as a new result
Then the new result is licensed by MVX-0000011
```

### Requirement: Saving needs a changed part and no task
**Save as a new result** SHALL be off while the **result** has no **changed part**, and while a **retake task** of the
**result** waits or is being made.

#### Scenario Outline: When saving is possible

```gherkin
Given <state>
When the user looks at the parts of the result
Then Save as a new result is <button>

Examples:
  | state                                                       | button |
  | no part has a new take                                      | off    |
  | part 2 has a new take that is chosen                        | on     |
  | part 2 has a new take and its original take is chosen       | off    |
  | part 2 has a new take and a task for part 3 waits           | off    |
  | part 2 has a new take and a task for part 3 is being made   | off    |
```

### Requirement: Saving asks about edits that were not made
When **parts** have an **unmade edit**, saving SHALL first say how many they are and SHALL offer to save without them or to go
back. Without an **unmade edit** it SHALL save at once.

#### Scenario: The user goes back to the edits

```gherkin
Given part 1 has a new take
And part 3 has the unmade edit "Потом пошёл сильный дождь."
When the user presses Save as a new result
Then the app says that 1 part has changed text that was not made again
When the user goes back
Then nothing is saved
And part 3 still holds "Потом пошёл сильный дождь."
```

#### Scenario: The user saves without the edits

```gherkin
Given part 1 has a new take
And part 3 has the unmade edit "Потом пошёл сильный дождь."
When the user saves the parts without the edits
Then part 3 of the new result says "Потом пошёл дождь."
```

#### Scenario: Nothing to ask

```gherkin
Given part 1 has a new take
And no part has an unmade edit
When the user presses Save as a new result
Then the new result is saved without a question
```

### Requirement: Takes go only after the new result is safe
When the file of the new **result** and its record are both on disk, all **takes** of the first **result** and its **unmade
edits** SHALL be deleted, the **takes** that were not chosen included, the view SHALL close, and the new **result** SHALL be
at the top of Results. When the file or the record cannot be written, or the format cannot be made, everything SHALL stay as it
was, no half-made **result** SHALL be left in Results, and the app SHALL say why. It SHALL NOT save in another format instead.
When the app or the engine ends during saving, the next start SHALL find either the whole new **result** or nothing of it. The
**takes** SHALL go only when file and record are there and fit each other, also when a program deletes files at that moment.

#### Scenario: After saving

```gherkin
Given part 2 has a new take
When the user saves the parts as a new result
Then the new result is at the top of Results
And the first result has no new takes
And Speak shows its text again
```

#### Scenario Outline: A save that fails loses nothing

```gherkin
Given part 2 has a new take
And <problem>
When the user saves the parts as a new result
Then the app says why it could not save
And part 2 still has its new take
And Results has no new result

Examples:
  | problem                                                 |
  | the disk is full                                        |
  | the record cannot be written                            |
  | Save as in Results is "MP3" and the MP3 encoder fails   |
```

#### Scenario Outline: The engine is killed while it saves

```gherkin
Given part 2 has a new take
And the engine is killed <moment>
When the app is closed and started again
Then <results>
And <takes>

Examples:
  | moment                                       | results                                      | takes                          |
  | before the new file has its name             | Results has no new result                    | part 2 still has its new take  |
  | after the new file has its name              | the new result is at the top of Results      | the first result has no new takes |
```
