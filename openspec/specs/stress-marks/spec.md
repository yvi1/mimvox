# stress-marks Specification

## Purpose

Say what a stress mark in Speak's text is, so the app reads it as the engine does and every model gets it.

## Requirements

### Requirement: A stress accent is ordinary text
The **Stress action** SHALL put a **stress accent**, a real U+0301 after the vowel, into the **stored text**. Speak's
text box SHALL draw the **stored text** as it is, a typed `+` included. Copy and Cut SHALL put the **stored text** of the
selection on the clipboard, `speak-text.txt` SHALL hold the **stored text**, and Generate SHALL send the engine the
**stored text** with its outer spaces trimmed, all as before this change.

#### Scenario Outline: The text box shows what it holds

```gherkin
Given the Speak language is Russian
And the text box holds "<stored>"
Then the text box shows "<stored>"

Examples:
  | stored |
  | м+ука  |
  | му́ка  |
  | замОк  |
```

#### Scenario: Copy gives the accent

```gherkin
Given the Speak language is Russian
And the text box holds "Настоящая мука."
And the caret is just before the "у" of "мука"
When the user presses the stress button
And the user selects all the text and copies it
Then the clipboard holds "Настоящая му́ка."
```

#### Scenario: The engine gets the accent

```gherkin
Given the Speak language is Russian
And the text box holds "Настоящая мука."
And the caret is just before the "у" of "мука"
When the user presses the stress button
And the user generates speech
Then the engine is asked to speak "Настоящая му́ка."
```

#### Scenario: The saved text keeps the accent

```gherkin
Given the Speak language is Russian
And the text box holds "Настоящая мука."
And the caret is just before the "у" of "мука"
When the user presses the stress button
Then speak-text.txt holds "Настоящая му́ка."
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
  | a sign newer than Unicode 16 after an acute | раму́᫝.                |
  | a name after 21 leading spaces              | МінОборони відповіло.   |
When the app and the engine each read every case
Then both find the same words and the same stressed vowels in every case
```

### Requirement: A plus and an acute reach every model the same way
For a **stress language**, the engine SHALL give each speech model the same text for a **word** marked with a `+` it reads as
a mark as for the same **word** marked with an acute after the vowel, when the stressed vowel has no grave. This pins the
engine's current behaviour; the engine does not change. A vowel that NFC joins with its grave into one letter (`ѝ`)
is outside this rule: the engine reads no `+` before it, as the **shared stress cases** show. Also outside it are a
vowel carrying another combining mark below it, such as a dot below, and a text longer than 2000 characters, which the
two forms can cut differently.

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
