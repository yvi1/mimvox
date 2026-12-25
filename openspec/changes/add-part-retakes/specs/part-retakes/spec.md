# part-retakes

## ADDED Requirements

### Requirement: A part is edited with Speak's tools
The text box of an open **part** SHALL hold the original text of its **chosen take** and SHALL have Speak's Marks, Normox,
Undo and Redo. Marks and Normox SHALL follow the model and the language of the **result**, not those in Speak's own Style.
Normox SHALL act on the open **part** only; with no **part** open it SHALL say so.

The scenarios of this capability use this **result** unless they say otherwise. It is Russian, was made in Personal mode,
its **parts view** is open, and its **parts** are:

| part | text                                            |
| ---- | ----------------------------------------------- |
| 1    | Утром мы вышли к старому замку.                 |
| 2    | На дверях висел тяжёлый замок. Рядом стоял воз. |
| 3    | Потом пошёл дождь.                              |

A paragraph ends after part 2.

#### Scenario: The tools follow the language of the result

```gherkin
Given the Speak language is English
And the user opened part 3 and typed "До реки 5 км."
When the user presses Replace in Normox
Then the text box of part 3 holds "До реки пять километров."
```

#### Scenario: Marks follow the model of the result

```gherkin
Given the model in Style whispers
And the parts of a result of a model that does not whisper are open
And part 2 is open
When the user opens Marks
Then the Whisper mark is greyed out
```

#### Scenario: Undo and redo work on the part

```gherkin
Given part 2 is open and its text box holds "Висел замок."
When the user changes the text to "Висел замо́к."
And the user undoes once
Then the text box of part 2 holds "Висел замок."
```

#### Scenario: Normox needs an open part

```gherkin
Given no part is open
Then Normox says "Open a part first."
```

### Requirement: Changing a part ticks it
Each **part** SHALL have a checkbox, and **Select all** SHALL tick or untick every **part** that no task is making. When the
text of a **part**, or the words that Normox has it say, differ from its **chosen take**, the **part** SHALL be ticked. When
they are the same again, it SHALL be unticked, unless the user ticked it. An emptied text box SHALL count as no change.

#### Scenario: A change ticks the part and taking it back unticks it

```gherkin
Given part 2 is open
When the user changes the text of part 2
Then part 2 is ticked
When the user undoes once
Then part 2 is not ticked
```

#### Scenario: A part the user ticked stays ticked

```gherkin
Given the user ticked part 2
When the user changes the text of part 2 and undoes the change
Then part 2 is ticked
```

#### Scenario: A change of the spoken words alone ticks the part

```gherkin
Given a result whose part 3 is "До реки 5 км." and was spoken as it is written
And the user opened part 3
Then part 3 is not ticked
When the user presses Highlight in Normox
Then the text box of part 3 still holds "До реки 5 км."
And part 3 is ticked
```

### Requirement: Ticked parts are made again as one task
**Make again** in an open **part** SHALL send that **part**; **Make again** at the bottom SHALL send all ticked **parts** and
SHALL say how many they are. One press SHALL add one **retake task** at the end of the queue, or add its **parts** to a task
of the same **result** that still waits. The sent **parts** SHALL no longer be ticked. A **part** SHALL be in one unfinished
task at most.

#### Scenario: Several parts are one task

```gherkin
Given the user ticked parts 1 and 3
And the queue has a text that waits
When the user presses Make again at the bottom
Then the queue ends with one task for parts 1 and 3
And no part is ticked
```

#### Scenario: Later parts join a task that waits

```gherkin
Given the queue is paused
And a task for part 1 waits
When the user makes part 3 again
Then the queue has one task, for parts 1 and 3
```

#### Scenario: Parts sent while a task is being made wait in another one

```gherkin
Given a task for part 1 is being made
When the user makes part 3 again
Then a second task, for part 3, waits in the queue
```

### Requirement: A task keeps what it was sent with
A **retake task** SHALL make each **part** from the text and the Normox words it had when it was sent. Until its **take** is
there or the task ends, the **part**'s text box, tools and checkbox SHALL be locked, and its **takes** SHALL NOT be chosen or
deleted; they can still be played. The row of the **part** SHALL say that it waits or is being made. The user SHALL be able
to leave the view and Speak while the task goes on.

#### Scenario: A waiting part is locked

```gherkin
Given a task for part 2 waits
When the user opens part 2
Then its text box cannot be edited
And its row says "waiting"
```

#### Scenario: The task goes on when the view is closed

```gherkin
Given a task for part 2 is being made
When the user goes back to the text
And the task finishes
Then the card of the result says "New takes in 1 part, not saved"
```

#### Scenario: An emptied text box makes the chosen take's text again

```gherkin
Given part 3 is open
When the user empties the text box and presses Make again in the part
Then the engine is asked to speak "Потом пошёл дождь." for part 3
```

### Requirement: Takes are made as the result was
Each **part** SHALL be made with the **result settings** and with the style and speed marks of its text, whatever Style says.
A text that was not changed SHALL keep its cut. A changed text SHALL be spoken in one piece when it is no longer than a usual
**part** of a long text: Speak's own short first piece only serves to start playing sooner. A longer text, and one with several
paragraphs, styles or speeds, SHALL be cut in pieces where Speak cuts, which SHALL be joined into one **take** with Speak's
pauses between them. Speak cuts a sentence only at a space, so a long text without spaces, as in Chinese, SHALL stay one piece.

#### Scenario: The settings of the result are used

```gherkin
Given the result was made with OmniVoice at speed 0.9
And the model in Style is VoxCPM2 and the speed is 1.2
When the user makes part 2 again
Then the engine makes part 2 with OmniVoice at speed 0.9
```

#### Scenario: A whispered part stays a whisper

```gherkin
Given a result of a model that whispers, whose part 1 is "[whisper] Не шуми."
When the user makes part 1 again without a change
Then the engine makes part 1 in the style "whisper"
```

#### Scenario: Two short sentences stay in one piece

```gherkin
Given the user opened part 2
When the user changes the text to "На дверях висел тяжёлый замо́к. Рядом стоял воз."
And the user makes part 2 again
Then the engine speaks both sentences of part 2 in one piece
```

#### Scenario: A style in the middle makes two pieces

```gherkin
Given the user opened part 3
When the user changes the text to "Потом пошёл дождь. [slow] Стало холодно."
And the user makes part 3 again
Then the engine speaks "Потом пошёл дождь." and then "Стало холодно." slowly
And part 3 has one more take
```

#### Scenario: A text too long for one part becomes one take

```gherkin
Given part 3 is open
When the user changes its text to five long sentences and makes it again
Then part 3 has one new take that speaks all five sentences
```

#### Scenario: A long text without spaces stays one piece

```gherkin
Given a Chinese result is open as parts
And the user opened part 1
When the user changes the text to 230 Chinese characters without a space
And the user makes part 1 again
Then the engine speaks all of part 1 in one piece
```

#### Scenario: A part with nothing to say does not stop the others

```gherkin
Given the text of part 1 was changed to "[laugh]" for a model without sounds
When the user makes parts 1 and 3 again
Then part 3 got a new take
And part 1 has none, is ticked and says why
```

### Requirement: A task that ends early loses nothing
When a **retake task** is stopped or fails, the **takes** it made SHALL stay, and its other **parts** SHALL be ticked again
with their texts. Its row in the queue SHALL have **Open parts** and no **Try again**. A task that was being made when the
app closed or the engine stopped by itself SHALL go on with the **parts** it has not made. The engine SHALL NOT begin a task
that would be lost if the app ended at that moment. So one press SHALL NOT give a **part** two **takes**, and SHALL NOT make
some of its **parts** and forget the others, whenever the app or the engine ends.

#### Scenario: A stopped task

```gherkin
Given a task for parts 1, 2 and 3 is being made
And part 1 is made
When the user stops the task
Then part 1 got a new take
And parts 2 and 3 are ticked
```

#### Scenario: A task that was cut off by closing the app

```gherkin
Given a task for parts 1, 2 and 3 is being made
And part 1 is made
When the app is closed and started again
Then the task goes on with part 2
And part 1 has one new take
```

#### Scenario: The app is killed as soon as a task starts

```gherkin
Given the app is killed as soon as the engine starts on part 1
When the user makes parts 1 and 2 again
And the app is started again
Then the task goes on by itself to its end
And part 1 has one new take
And part 2 has one new take
```

#### Scenario: A made part is sent again while its task still waits

```gherkin
Given a task for parts 1 and 2 was cut off after part 1 by closing the app
And the queue was paused when the app started again
When the user makes part 1 again and resumes the queue
Then part 1 has two new takes
And part 2 has one new take
```

#### Scenario: A deleted take is not made again

```gherkin
Given a task for parts 1 and 2 is being made
And part 1 is made and the user deleted its new take
When the app is closed and started again
Then the task goes on with part 2
And part 1 has only its original take
```

### Requirement: A new take is chosen and marked as new
A **take** that was just made SHALL become the **chosen take** of its **part** and SHALL be marked as new until it starts to
play for the first time, by any play button; dragging the seek bar over it is not playing. It SHALL NOT play by itself. Each **take** SHALL keep its own text and
SHALL record the licence it was made under, or that there was none. The list of **takes** SHALL show with two or more
**takes**, the **original take** first, and SHALL show their texts only when these, or their spoken words, differ.

#### Scenario: The new take is chosen and not played

```gherkin
Given part 2 is open
When the user makes part 2 again and the task finishes
Then part 2 has the takes "Original" and "Take 2"
And "Take 2" is chosen and marked as new
And nothing plays
```

#### Scenario: Playing takes the mark away

```gherkin
Given part 2 has a new take
When the user plays part 2
Then no take of part 2 is marked as new
```

#### Scenario: The same text is not repeated for each take

```gherkin
Given part 2 has a take made without a change of its text
When the user opens part 2
Then the list of its takes shows no texts
```

### Requirement: The user chooses and deletes takes
Choosing a **take** SHALL put its text in the text box, SHALL drop the **unmade edit** of the **part** and SHALL empty Undo
and Redo. Every **take** except the **original take** SHALL have a delete button that asks in the row of the **take** first.
When the **chosen take** is deleted, the one before it in the list SHALL be chosen. A **take** that plays SHALL stop when it
is deleted. What the user did last SHALL count: an edit from before it SHALL NOT come back later.

#### Scenario: Choosing an older take brings back its text

```gherkin
Given part 2 has a take with the text "На дверях висел тяжёлый замо́к."
When the user chooses the original take of part 2
Then the text box of part 2 holds "На дверях висел тяжёлый замок. Рядом стоял воз."
```

#### Scenario: An edit from before the choice does not come back

```gherkin
Given part 2 has a take with the text "На дверях висел тяжёлый замо́к."
When the user changes the text of part 2 and at once chooses the original take of part 2
And the app is closed and started again
And the user opens the parts of the result
Then part 2 has no unmade edit
```

#### Scenario Outline: Deleting a take

```gherkin
Given part 2 has the takes "Original", "Take 2" and "Take 3"
And the user chose "<chosen>"
When the user deletes "<deleted>" and confirms
Then "<then chosen>" is chosen

Examples:
  | chosen | deleted | then chosen |
  | Take 3 | Take 3  | Take 2      |
  | Take 2 | Take 2  | Original    |
  | Take 3 | Take 2  | Take 3      |
```

#### Scenario: Deleting asks first

```gherkin
Given part 2 has a new take
When the user presses the delete button of the new take and cancels
Then part 2 still has the new take
```

#### Scenario: The original take cannot be deleted

```gherkin
Given part 2 has a new take
When the user opens part 2
Then the original take has no delete button
```

### Requirement: Counts and marks show what is open
The line at the bottom SHALL count the **parts**, the **changed parts** and the **parts** with a **take** that was not played
yet; pressing one of the last two SHALL open the next such **part** after the open one, and start over at the end. While a
**retake task** of the **result** is being made, the line SHALL show its progress instead. The scale SHALL mark the
**parts** that are ticked, wait or are being made, and those that are changed or have a **take** not played yet; pressing a
mark SHALL open its **part**. Marks too near each other SHALL be drawn as one that opens the first of its **parts**.

#### Scenario: The line at the bottom

```gherkin
Given part 1 has a new take that was played
And part 2 has a new take that was not played
Then the line at the bottom reads "3 parts · 2 changed · 1 not played yet"
```

#### Scenario: Going to the next changed part

```gherkin
Given parts 1 and 3 are changed
And part 1 is open
When the user presses "2 changed"
Then the view shows part 3 open
When the user presses "2 changed"
Then the view shows part 1 open
```

#### Scenario: The progress of a task

```gherkin
Given a task for parts 1, 2 and 3 is being made
And part 1 is made
Then the line at the bottom reads "Making part 2 of 3"
```

#### Scenario: The scale marks ticked and changed parts

```gherkin
Given a result with 100 parts is open as parts
And part 20 is ticked and part 60 is changed
Then the scale has a mark at part 20 and another at part 60
When the user presses the mark at part 60
Then part 60 is open and on the screen
```

### Requirement: Takes stay with their result
The **takes** of a **result**, the choice among them, their new marks and the **unmade edits** SHALL stay until the
**result** is saved or they are deleted, also after a restart of the app or the engine; Undo and Redo need not. While the
**parts** are closed, the card of the **result** SHALL say what is going on: that a task waits, which **part** is being made,
or how many **parts** have new **takes** that are not saved. Deleting the **result**, in the app or through the HTTP API, SHALL
delete its **takes**, take its **parts** out of the queue, also when it is paused, and close its view. No **take** SHALL be
written for a **result** that is gone or whose file is another one now. **Takes** whose **result** is gone SHALL be deleted when
the engine starts.

#### Scenario: A restart keeps takes and edits

```gherkin
Given part 1 has a new take
And part 3 has the unmade edit "Потом пошёл сильный дождь."
When the app is closed and started again
And the user opens the parts of the result
Then the new take of part 1 is chosen and marked as new
And part 3 is ticked and holds "Потом пошёл сильный дождь."
```

#### Scenario: An edit without an engine survives closing the app

```gherkin
Given part 3 is open
And the engine stopped and does not start again
When the user changes the text to "Потом пошёл сильный дождь."
And the app is closed and started again with a working engine
And the user opens the parts of the result
Then part 3 is ticked and holds "Потом пошёл сильный дождь."
```

#### Scenario: Deleting the result ends its task

```gherkin
Given a task for parts 1 and 2 is being made
When the user deletes the result
Then the queue is not making it any more
And its takes are deleted
```

#### Scenario: Another program deletes the result

```gherkin
Given a task for parts 1 and 2 is being made
And the parts of the result are open
When a program deletes the result through the HTTP API
Then the queue is not making it any more
And its takes are deleted
And the parts view closes and the app says that the result was deleted
```

#### Scenario: Another program deletes a result whose task waits

```gherkin
Given the queue is paused
And a task for part 1 waits
And the parts of the result are open
When a program deletes the result through the HTTP API
Then the queue has no task for the result
And the parts view closes and the app says that the result was deleted
```

#### Scenario: Takes of a result that was deleted elsewhere

```gherkin
Given part 1 has a new take
And the file and the record of the result were removed in the file manager
When the engine starts
Then the takes of the result are deleted
```

### Requirement: Personal takes keep a result closed in Commercial mode
In Commercial mode a **result** made under a licence SHALL NOT open as **parts** while it has a **take** made without a
licence. The reason SHALL say that its new **takes** have to be saved or deleted in Personal mode first. The engine SHALL
refuse to save such a **result** in Commercial mode, also when the **take** is not chosen.

#### Scenario: A licensed result with a personal take

```gherkin
Given a result made under licence MVX-0427193
And part 2 has a take made in Personal mode
And Results shows its card with the Parts button on
When the app changes to Commercial mode
Then its Parts button is greyed out
And the reason says to save or delete its new takes in Personal mode
```

#### Scenario: Takes made under the licence do not close it

```gherkin
Given a result made under licence MVX-0427193
And part 2 has a take made in Commercial mode
When Results lists it in Commercial mode
Then its Parts button is on
```

#### Scenario: The engine refuses to save beside a personal take

```gherkin
Given a result made under licence MVX-0427193
And part 2 has a take made in Personal mode that is not chosen
And part 3 has a chosen take made in Commercial mode
And the engine is in Commercial mode
When a program asks the engine to save the parts of the result
Then the engine refuses with the reason "personal_takes"
```

### Requirement: Making again is off when the result's voice or model cannot speak
When the voice of the **result** was changed after it was made, the view SHALL say that new **takes** can sound different, and
they can be made. When the voice was deleted, or the voice, the model or another needed part of the **result settings** is
missing or not allowed in this mode, the **parts** SHALL open and play, every **Make again** SHALL be off, and the view SHALL
give the reason. No other voice, model or accent SHALL speak in its place. For a voice of unknown origin in Commercial mode
the app SHALL ask its usual question first.

#### Scenario Outline: When takes can be made

```gherkin
Given a result whose <what>
When the user opens its parts
Then the parts can be played
And Make again is <state>
And the view says <message>

Examples:
  | what                                     | state | message                                |
  | voice has not changed                    | on    | nothing about the voice                |
  | voice was trained again after it was made | on    | that new takes can sound different     |
  | voice has another sample now             | on    | that new takes can sound different     |
  | voice was deleted                        | off   | that the voice was deleted             |
  | model is not installed any more          | off   | which model is missing                 |
```

#### Scenario: A model that Commercial mode does not allow

```gherkin
Given a result made under licence MVX-0427193 with a model that Commercial mode refuses
And its voice is allowed in Commercial mode
And the app is in Commercial mode
When the user opens its parts
Then the parts can be played
And Make again is off and the view names the model
```

#### Scenario: A voice that Commercial mode does not allow

```gherkin
Given a result made under licence MVX-0427193 with a voice that Commercial mode refuses
And its model is allowed in Commercial mode
And the app is in Commercial mode
When the user opens its parts
Then the parts can be played
And Make again is off and the view names the voice
```

#### Scenario: A voice of unknown origin

```gherkin
Given a result made under licence MVX-0427193 with a voice of unknown origin
And the app is in Commercial mode
When the user makes part 2 again
Then the app asks its usual question about the voice
When the user answers that the voice may be used
Then the engine is asked to make part 2
```

#### Scenario: The model goes while a task waits

```gherkin
Given a task for part 2 waits
And the model of the result was removed in Modules
When the task's turn comes
Then the task fails and says which model is missing
And part 2 is ticked
```

### Requirement: The queue shows a retake task as one row
The row of a **retake task** SHALL name the **result** and its **parts**, shortened when there are many, and SHALL show the
progress by **parts**. A finished, stopped or failed row SHALL have **Open parts**, which opens the first **part** of the
task, or gives the reason when the **result** does not open, is gone or was replaced by another one of the same name.

#### Scenario: Opening the parts from the queue

```gherkin
Given a task for parts 2 and 3 is finished
When the user presses Open parts in the queue
Then Speak shows the parts of the result
And the view shows part 2 open
```

#### Scenario: Open parts on a deleted result

```gherkin
Given a task for part 2 is finished
And the result was deleted
When the user presses Open parts in the queue
Then the app says that the result was deleted
```

#### Scenario: Open parts when another result has the name now

```gherkin
Given a task for part 2 is finished
And another result with its record was put in the place of the result
When the user presses Open parts in the queue
Then the parts view does not open
And the app says that the file was changed after it was made
```
