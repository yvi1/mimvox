# result-parts

## ADDED Requirements

### Requirement: A Speak result records how it was made
Every Speak **result** made from this version on SHALL record its **result settings** as they were really used: a model
chosen as "Auto" is recorded as the model that spoke, and an accent or a stress reading that was not available is recorded
as the one that took its place. This SHALL hold for a **result** made through the HTTP API or MCP too. The fields that a
record had before SHALL keep their names and meaning.

#### Scenario: Auto is recorded as the model that spoke

```gherkin
Given the model in Style is "Auto"
And OmniVoice reads the Speak language
When the user generates speech
Then the result records the model "omnivoice"
```

#### Scenario Outline: Each setting is recorded

```gherkin
Given <setting> is <value>
When the user generates speech
Then the result records <setting> as <value>

Examples:
  | setting            | value   |
  | the Speak language | Russian |
  | the speed          | 0.9     |
  | the expressiveness | 1.1     |
  | the quality        | fast    |
  | the voice match    | 0.7     |
```

#### Scenario: A result of the HTTP API can be opened as parts

```gherkin
Given a program made a result through the HTTP API
When Results lists it
Then its Parts button is on
```

### Requirement: Each part records its original text
For each **part** the record SHALL hold, beside the spoken words and the times it holds today: the original text as the user
wrote it, with its marks; its style and speed; the places that Normox reads differently, with their words; and whether a
paragraph ends after the **part**. When one style or speed mark acts on several **parts**, the original text of each SHALL
begin with that mark, so that the text of a **part** alone says how it is spoken. The original texts together SHALL lose no
word of the text the user sent.

#### Scenario: A style mark stays with its part

```gherkin
Given a model that whispers
When the engine speaks "[whisper] Не шуми. Все уже спят."
Then the result records these parts
  | original text        | spoken words   | style   |
  | [whisper] Не шуми.   | Не шуми.       | whisper |
  | Все уже спят.        | Все уже спят.  | none    |
```

#### Scenario: A mark on a sentence cut in pieces is on each piece

```gherkin
Given a model that whispers
When the engine speaks a whispered sentence that is too long for one part
Then the original text of each of its parts begins with "[whisper]"
And each of its parts records the style "whisper"
```

#### Scenario: A number that only the speech says in words

```gherkin
Given Normox highlights "5 км" and says "пять километров"
When the user generates speech from "До реки 5 км."
Then part 1 records the original text "До реки 5 км."
And part 1 records the spoken words "До реки пять километров."
And part 1 records that "5 км" is read "пять километров"
```

#### Scenario: Paragraphs are recorded

```gherkin
When the engine speaks a text of two paragraphs with one sentence each
Then part 1 records that a paragraph ends after it
```

### Requirement: Only a result with a full record opens as parts
In Results, the card of a Speak **result** SHALL have a Parts button that opens its **parts view**. The button SHALL be
greyed out, with the reason beside it, when the **result** cannot be opened. A **result** SHALL be opened only when its
file still fits its record.

#### Scenario Outline: Which results open

```gherkin
Given <result>
When Results lists it
Then its Parts button is <state>
And the reason reads "<reason>"

Examples:
  | result                                              | state      | reason                                                                    |
  | a Speak result made by this version                 | on         |                                                                           |
  | a Speak result made by an older Mimvox              | greyed out | Made by an older Mimvox. Make the text again to open its parts.            |
  | an audio file that the user copied into the folder  | greyed out | Mimvox has no record of how this file was made.                           |
```

#### Scenario: A file that was changed does not open

```gherkin
Given a Speak result made by this version
And its file was replaced by a shorter one
When the user opens its parts
Then the parts view does not open
And the app says that the file was changed after it was made
```

### Requirement: Commercial mode does not open a result made without a licence
In Commercial mode a **result** made without a licence SHALL NOT open as **parts**, and the engine SHALL refuse to make
**takes** for it and to save it. When the mode changes to Commercial while such a **result** is open, its **parts view**
SHALL close with the reason, and its **takes** and **unmade edits** SHALL stay. The licence of a **result** SHALL be read as
the export reads it: from the file's own tag first, then from its record. A **result** made under a licence SHALL open in
both modes.

#### Scenario Outline: The mode and the licence decide

```gherkin
Given a result made <made>
And the app is in <mode> mode
When Results lists it
Then its Parts button is <state>

Examples:
  | made                      | mode       | state      |
  | without a licence         | Personal   | on         |
  | without a licence         | Commercial | greyed out |
  | under licence MVX-0427193 | Personal   | on         |
  | under licence MVX-0427193 | Commercial | on         |
```

#### Scenario: The engine refuses a result made without a licence

```gherkin
Given a result made without a licence
And the engine is in Commercial mode
When a program asks the engine to make part 1 of it again
Then the engine refuses with the reason "personal_file"
```

#### Scenario: The mode changes while the parts are open

```gherkin
Given the parts of a result made without a licence are open
And part 2 has a new take
When the app changes to Commercial mode
Then the parts view closes and the app says why
And the new take of part 2 is there again in Personal mode
```

### Requirement: The parts view takes the place of Speak's text
The **parts view** SHALL show in place of Speak's text box and SHALL list every **part** in order with its number, a play
button, the original text of its **chosen take** and its length. One **part** at most SHALL be open at a time. Closing the
view SHALL bring back Speak's text, its caret and its undo steps unchanged. While the view is open, nothing SHALL send
Speak's hidden text. Opening the **parts** of another **result**, or a queue item with **Open in Speak**, SHALL close the
view and lose nothing of it. A sound that plays when the view opens SHALL go on.

#### Scenario: Speak's text comes back as it was

```gherkin
Given the text box holds "Новый текст."
And the parts of a result are open
When the user goes back to the text
Then the text box shows "Новый текст."
```

#### Scenario: The hidden text is not sent

```gherkin
Given the text box holds "Новый текст."
And the parts of a result are open
When the user presses Ctrl+Enter
Then nothing is added to the queue
```

#### Scenario: One part is open at a time

```gherkin
Given the parts of a result are open
And part 1 is open
When the user opens part 3
Then only part 3 is open
```

#### Scenario: Another result's parts take its place

```gherkin
Given the parts of a result are open
And part 2 has the unmade edit "Замо́к."
When the user opens the parts of another result and then those of the first one again
Then part 2 still has the unmade edit "Замо́к."
```

### Requirement: Parts play alone and in their place
The play button of a **part** SHALL play its **chosen take**. With no **part** open, **Play all** SHALL play the **chosen
takes** of all **parts** from the first one, with the pauses of the **result**. With a **part** open the button SHALL read
**Play from here** and SHALL start one **part** before the open one, or with the open one when it is the first. The list
SHALL show which **part** plays. The queue's autoplay SHALL start nothing between two **parts**, and with **Loop** on the
whole run SHALL repeat, not its first **part**.

#### Scenario Outline: Where playing starts

```gherkin
Given a result with 4 parts is open as parts
And <open>
When the user presses "<button>"
Then the parts play in the order <order>

Examples:
  | open           | button         | order      |
  | no part is open | Play all       | 1, 2, 3, 4 |
  | part 3 is open | Play from here | 2, 3, 4    |
  | part 1 is open | Play from here | 1, 2, 3, 4 |
```

#### Scenario: The chosen take plays in its place

```gherkin
Given a result with 4 parts is open as parts
And part 3 has a new take
And part 3 is open
When the user presses "Play from here"
Then the new take of part 3 plays between part 2 and part 4
```

#### Scenario: Autoplay waits for the end of the run

```gherkin
Given a result with 4 parts is open as parts
And Autoplay is on
And the queue has a finished item that was not played
When the user presses "Play all"
Then the queue's item plays after part 4 and not before
```

### Requirement: The scale at the side is the scrollbar
A scale beside the list SHALL show which stretch of the list is on the screen, SHALL scroll the list when it is dragged,
and SHALL bring the **part** at that place into view when it is clicked. The view SHALL stay usable with 1,000 **parts**:
only the rows on the screen are built.

#### Scenario: A click on the scale goes to that place

```gherkin
Given a result with 1000 parts is open as parts
When the user clicks the end of the scale
Then part 1000 is on the screen
And part 1 is not
```

#### Scenario: A short list needs no scale

```gherkin
Given a result with 2 parts is open as parts
Then no scale is shown
```

### Requirement: Style shows the settings of the result
While the **parts view** is open, Style SHALL show the **result settings** instead of Speak's own, SHALL NOT let the user
change them, and SHALL say that new **takes** are made as the **result** was. Closing the view SHALL bring back Speak's own
settings unchanged.

#### Scenario: The settings are those of the result

```gherkin
Given the Speak language is English
And the speed is 1.2
And a Russian result made at speed 0.9 is open as parts
Then Style shows the language "Russian" and the speed "0.90×"
And no setting in Style can be changed
```

#### Scenario: Speak's own settings come back

```gherkin
Given the Speak language is English
And a Russian result is open as parts
When the user goes back to the text
Then the Speak language is English again
```

### Requirement: The parts view works without a mouse
Every **part**, **take** and action of the **parts view** SHALL be reachable and usable from the keyboard and SHALL have a
name for a screen reader that tells which **part** it belongs to. The marks on the scale are a second way to places that
the keyboard reaches through the list and the line at the bottom.

#### Scenario: A part can be opened and played from the keyboard

```gherkin
Given a result with 4 parts is open as parts
When the user reaches part 2 with the keyboard and opens it
Then part 2 is open
And the play button of part 2 can be reached with Tab
```

#### Scenario: A screen reader hears which part a button belongs to

```gherkin
Given a result with 4 parts is open as parts
When a screen reader reads the row of part 2
Then its play button is named "Play part 2"
And its checkbox is named "Make part 2 again"
```

### Requirement: Every locale has the texts of the parts view
Each of the 16 locales SHALL have every new text of the **parts view**, the **retake task** and saving, with the same
placeholders as the English texts.

#### Scenario: No locale misses a text of the parts view

```gherkin
Given the 16 locales of the app
When the parts texts of each locale are checked
Then every locale has each parts text with the English text's placeholders
```
