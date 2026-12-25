# stress-placement Specification

## Purpose

Let the user set, move or remove a word's main stress with one action on its vowel, as a real accent.

## Requirements

### Requirement: The stress button shows only for a stress language
Speak's text box head SHALL show the **stress button** when Style → Language is a **stress language** and SHALL hide it
otherwise. The button SHALL work the same with every model, Exact Ukrainian stress (HolosTTS) included.

#### Scenario Outline: The stress button follows the language

```gherkin
Given the Speak language is <language>
Then the stress button is <state>

Examples:
  | language   | state  |
  | Ukrainian  | shown  |
  | Russian    | shown  |
  | Belarusian | shown  |
  | English    | hidden |
```

#### Scenario: The stress button works with exact Ukrainian stress

```gherkin
Given the Speak language is Ukrainian
And exact Ukrainian stress is on
And the text box holds "співаком"
And the caret is just before the last "о" of "співаком"
When the user presses the stress button
Then the stored text is "співако́м"
```

### Requirement: The Stress action acts on the target vowel
The **stress button** (the а́ button in the text box head) and the **stress shortcut** SHALL act on the **target vowel**: a
selection of exactly one vowel; with an empty selection, the vowel just after the caret, else the vowel just before it in
the same **word**. A `+` that the engine reads as a mark of that vowel, and the marks after it, count as part of the vowel, for the caret and
for a selection. Any other selection SHALL give no **target vowel**.

#### Scenario: The vowel after the caret

```gherkin
Given the Speak language is Russian
And the text box holds "мука"
And the caret is just before the "у" of "мука"
When the user presses the stress button
Then the stored text is "му́ка"
```

#### Scenario: The vowel before the caret at the end of a word

```gherkin
Given the Speak language is Russian
And the text box holds "мука"
And the caret is at the end of the text
When the user presses the stress button
Then the stored text is "мука́"
```

#### Scenario: A selected vowel with its accent counts as one vowel

```gherkin
Given the Speak language is Russian
And the text box holds "му́ка"
And the "у́" of "му́ка" is selected
When the user presses the stress button
Then the stored text is "мука"
```

#### Scenario: A typed plus belongs to its vowel

```gherkin
Given the Speak language is Russian
And the text box holds "м+ука"
And the caret is just before the "+" of "м+ука"
When the user presses the stress button
Then the stored text is "му́ка"
```

### Requirement: Without a target vowel nothing changes
A vowel from which the engine would read no stress after an acute SHALL never be a **target vowel**: the only letter of
a one-letter **word** written as a capital (`О`). A vowel right after a digit or a Latin letter can be a **target
vowel**, as the engine reads its acute. A vowel SHALL also not be a **target vowel** when its edit, read again, would
not give the intended stress, would give the **word** a second main stress, or would split or join **words**. With no **target vowel**, the **stress button** SHALL be greyed out and the
**stress shortcut** SHALL change nothing.

#### Scenario Outline: No target vowel greys out the button

```gherkin
Given the Speak language is Russian
And the text box holds "<text>"
And <place>
Then the stress button is greyed out

Examples:
  | text   | place                                        |
  | взгляд | the caret is just before the "г" of "взгляд" |
  | мука   | the "му" of "мука" is selected               |
  | О      | the caret is just before the "О" of "О"      |
  | аˊ+о   | the caret is just before the "а" of "аˊ+о"   |
```

#### Scenario: A vowel after a digit can take a stress

```gherkin
Given the Speak language is Russian
And the text box holds "2угол"
And the caret is just before the "у" of "2угол"
When the user presses the stress button
Then the stored text is "2у́гол"
```

#### Scenario: The shortcut changes nothing without a target vowel

```gherkin
Given the Speak language is Russian
And the text box holds "взгляд"
And the caret is just before the "г" of "взгляд"
When the user presses the stress shortcut
Then the stored text is "взгляд"
```

#### Scenario: The shortcut leaves a stress that cannot be removed

```gherkin
Given the Speak language is Russian
And the text box holds "аˊ+о"
And the caret is just before the "а" of "аˊ+о"
When the user presses the stress shortcut
Then the stored text is "аˊ+о"
```

### Requirement: A word keeps one main stress
On a **target vowel** with no acute and no **capital mark**, the **Stress action** SHALL put a **stress accent** after it
and remove the **word**'s other **stress marks**: acutes, the `+` signs the engine reads as marks, and a **capital
mark**, lowercased. A **capital mark** is a capital vowel that the engine reads as the stress once every `+` and acute is
taken out of its **word**. A `+` before the **target vowel** that the engine reads as a mark SHALL be replaced by the
accent. A `+` the engine does not read as a mark (`a+угол`, the second of `++`) SHALL be left where it is.
**Secondary stress marks** SHALL be left as they are, except a grave on the **target vowel**, which the stress SHALL
replace. The parts of a hyphenated **word** are separate **words**.

#### Scenario Outline: Setting or moving the stress

```gherkin
Given the Speak language is <language>
And the text box holds "<before>"
And the caret is just before the <vowel> of "<word>"
When the user presses the stress button
Then the stored text is "<after>"

Examples:
  | language  | before            | vowel        | word              | after             |
  | Russian   | мука              | "у"          | мука              | му́ка             |
  | Russian   | м+ука             | "а"          | м+ука             | мука́             |
  | Russian   | му́ка             | "а"          | му́ка             | мука́             |
  | Russian   | м+ука             | "у"          | м+ука             | му́ка             |
  | Russian   | замОк             | "а"          | замОк             | за́мок            |
  | Russian   | з+амОк            | "а"          | з+амОк            | за́мок            |
  | Russian   | Фено́ме́н         | first "е"    | Фено́ме́н         | Фе́номен          |
  | Ukrainian | співако´м         | "і"          | співако´м         | спі́ваком         |
  | Russian   | а̀втомо̀того́нщих | fourth vowel | а̀втомо̀того́нщих | а̀втомо̀то́гонщих |
  | Russian   | а̀втомо̀того́нщих | "а̀"         | а̀втомо̀того́нщих | а́втомо̀тогонщих  |
  | Russian   | пла̀щ‑пала́тка    | "а̀"         | пла̀щ‑пала́тка    | пла́щ‑пала́тка    |
  | Russian   | мо́л++око         | first "о"    | око               | мо́л++о́ко        |
```

### Requirement: Acting on a stressed vowel removes its mark
On a **target vowel** that has an acute or is a **capital mark** the engine reads, the **Stress action** SHALL remove
that vowel's acutes and any `+` the engine reads as its mark, and SHALL leave the **word**'s other **stress marks**.
When no other mark remains, a **capital mark** of the **word** SHALL be lowercased, so that removing a mark never makes
the engine read a stress the **word** did not have. Every other letter SHALL keep its case.

#### Scenario Outline: Removing a stress

```gherkin
Given the Speak language is <language>
And the text box holds "<before>"
And the caret is just before the <vowel> of "<word>"
When the user presses the stress button
Then the stored text is "<after>"

Examples:
  | language  | before    | vowel | word      | after    |
  | Russian   | му́ка     | "у́"  | му́ка     | мука     |
  | Russian   | м+у́ка    | "у́"  | м+у́ка    | мука     |
  | Russian   | замОк     | "О"   | замОк     | замок    |
  | Russian   | Фено́ме́н | "о́"  | Фено́ме́н | Феноме́н |
  | Russian   | за́мОк    | "а́"  | за́мОк    | замок    |
  | Ukrainian | співако´м | "о´"  | співако´м | співаком |
  | Russian   | А́О       | "А́"  | А́О       | АО       |
  | Russian   | ЗА́МОК    | "А́"  | ЗА́МОК    | ЗАМОК    |
```

### Requirement: Capitals count only where the engine reads them
Whether a capital vowel is a **capital mark** SHALL follow the engine's rule. The **Stress action** SHALL NOT change the
case of a capital the engine does not read as a stress: a name such as `МінОборони` in mid-sentence, or any letter of an
all-caps **word**. At a sentence start the engine reads such a capital as the stress, and the action treats it so.

#### Scenario Outline: Capitals in names and all-caps words

```gherkin
Given the Speak language is <language>
And the text box holds "<before>"
And the caret is just before the <vowel> of "<word>"
When the user presses the stress button
Then the stored text is "<after>"

Examples:
  | language  | before                 | vowel | word       | after                   |
  | Ukrainian | Лист від МінОборони.   | "і"   | МінОборони | Лист від Мі́нОборони.   |
  | Ukrainian | МінОборони повідомило. | "і"   | МінОборони | Мі́ноборони повідомило. |
  | Russian   | ЗАМОК                  | "А"   | ЗАМОК      | ЗА́МОК                  |
```

### Requirement: The Stress action keeps the caret and selection
The **stress button** and the **stress shortcut** SHALL leave the text box's caret and selection on the same letters, also
after Undo and Redo of the action. The caret SHALL never end between a vowel and its **stress accent**.

#### Scenario: The button keeps the selection on the same letters

```gherkin
Given the Speak language is Russian
And the text box holds "мука"
And the "у" of "мука" is selected
When the user presses the stress button
Then the stored text is "му́ка"
And the selection is the "у́" of "му́ка"
```

#### Scenario: The shortcut keeps the selection on the same letters

```gherkin
Given the Speak language is Russian
And the text box holds "мука"
And the "у" of "мука" is selected
When the user presses the stress shortcut
Then the stored text is "му́ка"
And the selection is the "у́" of "му́ка"
```

#### Scenario: A caret after the vowel ends after its accent

```gherkin
Given the Speak language is Russian
And the text box holds "мука"
And the caret is just after the "у" of "мука"
When the user presses the stress button
Then the stored text is "му́ка"
And the caret ends up just after the "у́" of "му́ка"
```

#### Scenario: Redo keeps the caret where it was

```gherkin
Given the Speak language is Russian
And the text box holds "мука"
And the caret is just before the "у" of "мука"
When the user presses the stress button
And the user undoes once
And the user redoes once
Then the stored text is "му́ка"
And the caret ends up just before the "у́" of "му́ка"
```

### Requirement: The stress shortcut
Ctrl+' on Windows and Linux, and Cmd+' on macOS, SHALL perform the **Stress action** while the text box has the
keyboard focus and the language is a **stress language**. The shortcut SHALL be matched by where the key sits (the
apostrophe key of a US keyboard), whatever character the layout gives it or none, so it works on Ukrainian, Russian and
Belarusian layouts on every system. Another key that types an apostrophe SHALL NOT be the shortcut.

#### Scenario Outline: The shortcut works on each keyboard layout

```gherkin
Given the Speak language is Russian
And the app runs on <platform>
And the keyboard layout is <layout>
And the text box holds "мука"
And the caret is just before the "у" of "мука"
When the user presses the stress shortcut
Then the stored text is "му́ка"

Examples:
  | platform | layout     |
  | Windows  | English US |
  | Windows  | English US International |
  | Linux    | Russian    |
  | Windows  | Ukrainian  |
  | macOS    | English US |
  | macOS    | Russian    |
  | macOS    | Ukrainian  |
  | macOS    | Belarusian |
  | Linux    | German     |
```

#### Scenario: Another key that types an apostrophe is not the shortcut

```gherkin
Given the Speak language is Russian
And the app runs on Windows
And the keyboard layout is French
And the text box holds "мука"
And the caret is just before the "у" of "мука"
When the user presses Ctrl with the key that types "'" on that layout
Then the stored text is "мука"
```

#### Scenario: The shortcut does nothing in another language

```gherkin
Given the Speak language is English
And the text box holds "мука"
And the caret is just before the "у" of "мука"
When the user presses the stress shortcut
Then the stored text is "мука"
```

#### Scenario: The shortcut needs the text box's focus

```gherkin
Given the Speak language is Russian
And the text box holds "мука"
And the caret is just before the "у" of "мука"
And the keyboard focus is outside the text box
When the user presses the stress shortcut
Then the stored text is "мука"
```

### Requirement: One Stress action is one undo step
Each **Stress action** SHALL be one step for Undo and Redo, whatever marks it adds, removes or lowercases.

#### Scenario: Undo and redo a moved stress

```gherkin
Given the Speak language is Russian
And the text box holds "замОк"
And the caret is just before the "а" of "замОк"
When the user presses the stress button
And the user undoes once
Then the stored text is "замОк"
When the user redoes once
Then the stored text is "за́мок"
```

### Requirement: The stress button can be found and named
The **stress button** SHALL have a tooltip that names the **stress shortcut** with the platform's keys, as Undo's tooltip
does, and a screen-reader label. It SHALL be reachable and pressable from the keyboard.

#### Scenario Outline: The tooltip names the platform's keys

```gherkin
Given the Speak language is Russian
And the app runs on <platform>
When the user points at the stress button
Then its tooltip names "<keys>"

Examples:
  | platform | keys   |
  | Windows  | Ctrl+' |
  | Linux    | Ctrl+' |
  | macOS    | Cmd+'  |
```

#### Scenario: The stress button can be reached and pressed from the keyboard

```gherkin
Given the Speak language is Russian
And the text box holds "мука"
And the caret is just before the "у" of "мука"
When the user reaches the stress button with Tab and presses Space
Then the stored text is "му́ка"
And the text box has the keyboard focus
```

#### Scenario: A screen reader names the button

```gherkin
Given the Speak language is Russian
When a screen reader reads the text box head
Then it names the stress button
```
