# Stress display

## ADDED Requirements

### Requirement: A plus mark is drawn as an accent in a stress language
When Style → Language is a **stress language**, Speak's text box SHALL draw each `+` from which the engine reads a
stressed vowel as a **drawn accent**: the `+` is not drawn, and the vowel after it is drawn with an acute (U+0301).
Such a stressed vowel SHALL show one accent, also when an acute in any form (U+0301, `´`, `ˊ`) or a grave follows it.

#### Scenario Outline: A plus the engine reads is drawn as an accent

```gherkin
Given the Speak language is <language>
And the text box holds "<stored>"
Then the text box shows "<shown>"

Examples:
  | language   | stored    | shown     |
  | Russian    | м+ука     | му́ка      |
  | Ukrainian  | співак+ом | співако́м  |
  | Belarusian | з+амак    | за́мак     |
  | Russian    | м+у́ка     | му́ка      |
  | Russian    | м+у´ка    | му́ка      |
  | Russian    | м+у̀ка     | му́ка      |
  | Russian    | 2уг+ол    | 2уго́л     |
```

### Requirement: Other text is drawn as typed
Speak's text box SHALL draw as typed a `+` from which the engine reads no stressed vowel, every `+` in a language that
is not a **stress language**, a capital vowel, and a typed or pasted acute. Changing Style → Language SHALL redraw the
text at once.

#### Scenario Outline: Marks drawn as typed

```gherkin
Given the Speak language is <language>
And the text box holds "<stored>"
Then the text box shows "<stored>"

Examples:
  | language | stored   |
  | Russian  | 2+угол   |
  | Russian  | a+b      |
  | Russian  | замОк    |
  | Russian  | му́ка     |
  | Russian  | +О       |
  | Russian  | м+ѝр     |
  | English  | м+ука    |
```

#### Scenario: Changing the language redraws the marks

```gherkin
Given the Speak language is Russian
And the text box holds "м+ука"
When the user changes the Speak language to English
Then the text box shows "м+ука"
```

### Requirement: The stored text keeps every mark as typed
The **stored text** SHALL keep each **stress mark** exactly as it was typed, pasted or set by the **Stress action**.
Copy and Cut SHALL put the **stored text** of the selection on the clipboard, `speak-text.txt` SHALL hold the
**stored text**, and Generate SHALL send the engine the **stored text** with its outer spaces trimmed, all as before
this change. A `+` typed before a vowel SHALL be kept as a `+` and, where the engine reads a stressed vowel from it,
drawn as an accent at once.

#### Scenario: Copy gives the plus

```gherkin
Given the Speak language is Russian
And the text box holds "Настоящая м+ука."
When the user selects all the text and copies it
Then the clipboard holds "Настоящая м+ука."
```

#### Scenario: The engine gets the plus

```gherkin
Given the Speak language is Russian
And the text box holds "Настоящая м+ука."
When the user generates speech
Then the engine is asked to speak "Настоящая м+ука."
```

#### Scenario: The saved text keeps the plus

```gherkin
Given the Speak language is Russian
And the text box is empty
When the user types "Настоящая м+ука."
Then speak-text.txt holds "Настоящая м+ука."
```

#### Scenario: A pasted acute stays an acute

```gherkin
Given the Speak language is Russian
And the text box is empty
When the user pastes "му́ка"
Then the stored text is "му́ка"
```

#### Scenario: A typed plus is drawn at once

```gherkin
Given the Speak language is Russian
And the text box holds "мука"
And the caret is just before the "у" of "мука"
When the user types "+"
Then the text box shows "му́ка"
And the stored text is "м+ука"
And the caret ends up just before the "у́" of "му́ка"
```

### Requirement: Editing treats a drawn accent as part of its letter
The caret and the ends of a selection SHALL never stand inside a **drawn accent**: after an edit that draws a new
accent around the caret, such as a typed `+`, the caret SHALL stand just before the stressed vowel, so the next edit
keeps the `+` with its vowel. Backspace after a vowel with a **drawn accent**, or Delete before it, SHALL remove the
vowel together with its `+` and every mark after it, so no `+` or mark is left without its vowel.

#### Scenario: The next edit after a typed plus keeps the plus with its vowel

```gherkin
Given the Speak language is Russian
And the speech model reads the mark "laugh"
And the text box holds "мука"
And the caret is just before the "у" of "мука"
When the user types "+"
And the user inserts the mark "laugh" from Marks
Then the stored text is "м [laugh] +ука"
```

#### Scenario: Backspace removes the vowel with its mark

```gherkin
Given the Speak language is Russian
And the text box holds "м+ука"
And the caret is just after the "у́" of "му́ка"
When the user presses Backspace
Then the stored text is "мка"
```

#### Scenario Outline: Delete removes the vowel with all its marks

```gherkin
Given the Speak language is Russian
And the text box holds "<stored>"
And the caret is just before the "у́" of "му́ка"
When the user presses Delete
Then the stored text is "мка"

Examples:
  | stored |
  | м+ука  |
  | м+у̀ка  |
  | м+у´ка |
```

### Requirement: Moving and selecting treat a drawn accent as part of its letter
The caret SHALL step over a vowel with a **drawn accent** in one move. Double-click SHALL select the whole **word**,
also on its stressed vowel, and also when that vowel ends the **word** after an apostrophe, after a letter with a
mark, or after a U+E000 sign that the engine leaves out. Moving the caret word by word SHALL stop before and after a
vowel with a **drawn accent**, as it stops at a typed `+` today.

#### Scenario: The caret steps over a drawn accent in one move

```gherkin
Given the Speak language is Russian
And the text box holds "м+ука"
And the caret is just before the "у́" of "му́ка"
When the user moves the caret one character right
Then the caret ends up just after the "у́" of "му́ка"
```

#### Scenario: Double-click selects the whole stressed word

```gherkin
Given the Speak language is Russian
And the text box holds "Настоящая м+ука."
When the user double-clicks the "у́" of "му́ка"
Then the selection is the word "му́ка"
```

#### Scenario Outline: Double-click selects a word that ends in a stressed vowel

```gherkin
Given the Speak language is <language>
And the text box holds "<stored>"
When the user double-clicks the "<vowel>" of "<word>"
Then the selection is the word "<word>"

Examples:
  | language  | stored    | vowel | word |
  | Ukrainian | Він п’+є. | є́     | п’є́  |
  | Russian   | Это мо̀+я. | я́     | мо̀я́  |
  | Russian   | Это он+а. | а́     | она́  |
```

#### Scenario: Word-by-word motion steps over the stressed vowel as one unit

```gherkin
Given the Speak language is Russian
And the text box holds "м+ука и сахар"
And the caret is just after the "м" of "му́ка"
When the user moves the caret one word right
Then the caret ends up just after the "у́" of "му́ка"
```

### Requirement: The app reads marks by the engine's rule
The app SHALL decide what a **word** is and which `+`, acutes (U+0301, `´`, `ˊ`) and capitals are **stress marks** as
`take_marks` and `_read` do for the text Generate sends, after the engine's earlier steps in their order: trim, pieces,
NFC, removing U+E000, and a phoneme group such as `[B EY1 S]` as one sign. Later steps, such as spelling out numbers
(`2уг+ол` becomes `дваугол`), are outside this rule. The **shared stress cases** SHALL be read by both the app's tests
and the engine's tests.

#### Scenario: The app and the engine agree on the shared cases

```gherkin
Given the shared stress cases, which include
  | kind                                        | example                 |
  | a plus after a Cyrillic letter              | м+ука                   |
  | a plus at the start of a word               | +он                     |
  | a plus after a digit                        | 2+угол                  |
  | a plus after a Latin letter                 | a+угол                  |
  | a plus on a later vowel after a digit       | 2уг+ол                  |
  | a combining acute                           | му́ка                    |
  | a spacing acute                             | співако´м               |
  | a plus and an acute on one vowel            | м+у́ка                   |
  | a capital inside a word                     | замОк                   |
  | a name in mid-sentence                      | Лист від МінОборони.    |
  | a name at a sentence start                  | МінОборони повідомило.  |
  | an all-caps word                            | ЗАМ+ОК                  |
  | a one-letter all-caps word                  | +О                      |
  | graves                                      | а̀втомо̀того́нщих          |
  | a hyphenated word                           | пла̀щ‑пала́тка            |
  | an apostrophe                               | м'+ясо                  |
  | a stressed vowel ending a word after ’      | Він п’+є.               |
  | a plus before и with a combining grave      | м+ѝр                    |
  | a plus before у with a combining breve      | +ў                      |
  | a phoneme group before a name               | [B EY1 S] МінОборони.   |
  | a phoneme group with the Kelvin sign        | [K EY1] МінОборони.     |
  | a U+E000 sign inside a word                 | он+а.                  |
  | a U+E000 sign between a digit and a plus    | 2+угол                  |
  | a name after 21 leading spaces              | МінОборони відповіло.   |
When the app and the engine each read every case
Then both find the same words and the same stressed vowels in every case
```

### Requirement: A plus and an acute reach every model the same way
For a **stress language**, the engine SHALL give each speech model the same text for a **word** marked with `+` as
for the same **word** marked with an acute after the vowel, when the stressed vowel has no grave. This pins the
engine's current behaviour; the engine does not change. A vowel that NFC joins with its grave into one letter (`ѝ`)
is outside this rule: the engine reads no `+` before it, as the **shared stress cases** show.

#### Scenario Outline: Both forms give each model the same text

```gherkin
Given the text's language is <language>
When the engine prepares "<plus>" and "<acute>" for each speech model
Then each speech model gets the same text for both

Examples:
  | language   | plus             | acute             |
  | Russian    | Настоящая м+ука. | Настоящая му́ка.   |
  | Ukrainian  | Співак+ом співав. | Співако́м співав.  |
  | Belarusian | Стары з+амак.    | Стары за́мак.      |
```
