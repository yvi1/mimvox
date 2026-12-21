# Stress placement

## ADDED Requirements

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
Then the stored text is "співак+ом"
```

### Requirement: The Stress action acts on the target vowel
The **stress button** (the а́ button in the text box head) and the **stress shortcut** SHALL act on the **target vowel**: a
selection of exactly one vowel, a vowel with its accent counting as one; with an empty selection, the vowel just after
the caret, else the vowel just before it in the same **word**. Any other selection SHALL give no **target vowel**.

#### Scenario: The vowel after the caret

```gherkin
Given the Speak language is Russian
And the text box holds "мука"
And the caret is just before the "у" of "мука"
When the user presses the stress button
Then the stored text is "м+ука"
```

#### Scenario: The vowel before the caret at the end of a word

```gherkin
Given the Speak language is Russian
And the text box holds "мука"
And the caret is at the end of the text
When the user presses the stress button
Then the stored text is "мук+а"
```

#### Scenario: A selected vowel with its accent counts as one vowel

```gherkin
Given the Speak language is Russian
And the text box holds "м+ука"
And the "у́" of "му́ка" is selected
When the user presses the stress button
Then the stored text is "мука"
```

### Requirement: Without a target vowel nothing changes
A vowel from which the engine would read no stress after a `+` SHALL never be a **target vowel**, for any of the three
ways: a vowel right after a digit or a Latin letter (the `у` of `2угол`; its `о` can still take a stress), and the
only letter of a one-letter **word** written as a capital (`О`). With no **target vowel**, the **stress button** SHALL
be greyed out and the **stress shortcut** SHALL change nothing.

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
  | 2угол  | the caret is just before the "у" of "2угол"  |
  | О      | the caret is just before the "О" of "О"      |
```

#### Scenario: A later vowel after a digit can take a stress

```gherkin
Given the Speak language is Russian
And the text box holds "2угол"
And the caret is just before the "о" of "2угол"
When the user presses the stress button
Then the stored text is "2уг+ол"
```

#### Scenario: The shortcut changes nothing without a target vowel

```gherkin
Given the Speak language is Russian
And the text box holds "взгляд"
And the caret is just before the "г" of "взгляд"
When the user presses the stress shortcut
Then the stored text is "взгляд"
```

### Requirement: A word keeps one main stress
On a **target vowel** without a **stress mark**, the **Stress action** SHALL remove the **word**'s other **stress
marks** and put a `+` before the **target vowel**. A capital that the engine reads as the **word**'s stress counts as
a **stress mark** and SHALL be lowercased when it is removed. **Secondary stress marks** SHALL be left as they are,
except a grave on the **target vowel**, which the stress SHALL replace. The parts of a hyphenated **word** are separate
**words**.

#### Scenario Outline: Setting or moving the stress

```gherkin
Given the Speak language is <language>
And the text box holds "<before>"
When the user stress-clicks the <vowel> of "<word>"
Then the stored text is "<after>"

Examples:
  | language  | before            | vowel        | word              | after              |
  | Russian   | мука              | "у"          | мука              | м+ука              |
  | Russian   | м+ука             | "а"          | му́ка              | мук+а              |
  | Russian   | му́ка              | "а"          | му́ка              | мук+а              |
  | Russian   | замОк             | "а"          | замОк             | з+амок             |
  | Russian   | Фено́ме́н           | first "е"    | Фено́ме́н           | Ф+еномен           |
  | Ukrainian | співако´м         | "і"          | співако´м         | сп+іваком          |
  | Russian   | а̀втомо̀того́нщих     | fourth vowel | а̀втомо̀того́нщих     | а̀втомо̀т+огонщих     |
  | Russian   | а̀втомо̀того́нщих     | "а̀"          | а̀втомо̀того́нщих     | +автомо̀тогонщих     |
  | Russian   | пла̀щ‑пала́тка       | "а̀"          | пла̀щ‑пала́тка       | пл+ащ‑пала́тка       |
```

### Requirement: Acting on a stressed vowel removes its mark
On a **target vowel** that has a **stress mark**, the **Stress action** SHALL remove that vowel's marks (a `+`, an
acute, or a capital the engine reads as the stress, lowercased) and SHALL leave the **word**'s other **stress marks**.
A capital that the engine ignored only because of the removed mark SHALL be lowercased too, so that removing a mark
never makes the engine read a stress the **word** did not have.

#### Scenario Outline: Removing a stress

```gherkin
Given the Speak language is Russian
And the text box holds "<before>"
When the user stress-clicks the "<vowel>" of "<word>"
Then the stored text is "<after>"

Examples:
  | before   | vowel | word     | after    |
  | м+ука    | у́     | му́ка     | мука     |
  | му́ка     | у́     | му́ка     | мука     |
  | м+у́ка    | у́     | му́ка     | мука     |
  | замОк    | О     | замОк    | замок    |
  | Фено́ме́н  | о́     | Фено́ме́н  | Феноме́н  |
  | з+амОк   | а́     | за́мОк    | замок    |
```

### Requirement: Capitals count only where the engine reads them
Whether a capital vowel is a **stress mark** SHALL follow the engine's rule. The **Stress action** SHALL NOT change
the case of a capital the engine does not read as a stress: a name such as `МінОборони` in mid-sentence, or any letter
of an all-caps **word**. At a sentence start the engine reads such a capital as the stress, and the action treats it
so.

#### Scenario Outline: Capitals in names and all-caps words

```gherkin
Given the Speak language is <language>
And the text box holds "<before>"
When the user stress-clicks the "<vowel>" of "<word>"
Then the stored text is "<after>"

Examples:
  | language  | before                  | vowel | word        | after                    |
  | Ukrainian | Лист від МінОборони.    | і     | МінОборони  | Лист від М+інОборони.    |
  | Ukrainian | МінОборони повідомило.  | і     | МінОборони  | М+іноборони повідомило.  |
  | Russian   | ЗАМОК                   | А     | ЗАМОК       | З+АМОК                   |
```

### Requirement: The Stress action keeps the caret and selection
The **stress button**, the **stress shortcut** and the **stress-click** SHALL leave the text box's caret and selection on
the same letters, also after Undo and Redo of the action.

#### Scenario: The button keeps the selection on the same letters

```gherkin
Given the Speak language is Russian
And the text box holds "мука"
And the "у" of "мука" is selected
When the user presses the stress button
Then the stored text is "м+ука"
And the selection is the "у́" of "му́ка"
```

#### Scenario: The shortcut keeps the selection on the same letters

```gherkin
Given the Speak language is Russian
And the text box holds "мука"
And the "у" of "мука" is selected
When the user presses the stress shortcut
Then the stored text is "м+ука"
And the selection is the "у́" of "му́ка"
```

#### Scenario: A stress-click keeps a selection elsewhere

```gherkin
Given the Speak language is Russian
And the text box holds "Настоящая мука."
And the "Настоящая" of "Настоящая мука." is selected
When the user stress-clicks the "у" of "мука"
Then the stored text is "Настоящая м+ука."
And the selection is the "Настоящая" of "Настоящая му́ка."
```

#### Scenario: Redo keeps the caret where it was

```gherkin
Given the Speak language is Russian
And the text box holds "Настоящая мука."
And the caret is at the end of the text
When the user stress-clicks the "у" of "мука"
And the user undoes once
And the user redoes once
Then the stored text is "Настоящая м+ука."
And the caret ends up at the end of the text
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
Then the stored text is "м+ука"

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

### Requirement: The stress-click
A **stress-click** (Ctrl+click on Windows and Linux, Cmd+click on macOS) on a vowel that can be a **target vowel**
SHALL perform the **Stress action** on that vowel, give the text box the keyboard focus and keep its caret and
selection. A **stress-click** anywhere else, or in a language that is not a **stress language**, SHALL act as an
ordinary click. Plain clicks, drags, double-clicks and Shift+clicks SHALL work as before.

#### Scenario: A stress-click keeps the caret where it was

```gherkin
Given the Speak language is Russian
And the text box holds "Настоящая мука."
And the caret is at the end of the text
And the keyboard focus is outside the text box
When the user stress-clicks the "у" of "мука"
Then the stored text is "Настоящая м+ука."
And the caret ends up at the end of the text
And the text box has the keyboard focus
```

#### Scenario Outline: A stress-click that is an ordinary click

```gherkin
Given the Speak language is <language>
And the text box holds "<text>"
When the user stress-clicks the "<letter>" of "<text>"
Then the stored text is "<text>"
And the caret ends up next to the "<letter>" of "<text>"

Examples:
  | language | text  | letter |
  | Russian  | мука  | м      |
  | English  | мука  | у      |
  | Russian  | 2угол | у      |
```

#### Scenario: A plain click places the caret only

```gherkin
Given the Speak language is Russian
And the text box holds "мука"
When the user clicks the "у" of "мука"
Then the stored text is "мука"
And the caret ends up next to the "у" of "мука"
```

### Requirement: One Stress action is one undo step
Each **Stress action** SHALL be one step for Undo and Redo, whatever marks it adds, removes or lowercases.

#### Scenario: Undo and redo a moved stress

```gherkin
Given the Speak language is Russian
And the text box holds "замОк"
When the user stress-clicks the "а" of "замОк"
And the user undoes once
Then the stored text is "замОк"
When the user redoes once
Then the stored text is "з+амок"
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
Then the stored text is "м+ука"
And the text box has the keyboard focus
```

#### Scenario: A screen reader names the button

```gherkin
Given the Speak language is Russian
When a screen reader reads the text box head
Then it names the stress button
```
