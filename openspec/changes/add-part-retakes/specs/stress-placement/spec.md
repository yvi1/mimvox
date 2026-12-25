# stress-placement

## MODIFIED Requirements

### Requirement: The stress button shows only for a stress language
Speak's text box head SHALL show the **stress button** when Style → Language is a **stress language** and SHALL hide it
otherwise. The text box of a **part** SHALL have the **stress button** when the language of the **result** is a **stress
language**, whatever Style → Language was before the **parts view** opened. The button SHALL work the same with every model,
Exact Ukrainian stress (HolosTTS) included, and in both text boxes.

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

#### Scenario Outline: In a part the language of the result decides

```gherkin
Given the Speak language is <speak language>
And a <result language> result is open as parts
And part 1 is open
Then the stress button of the part is <state>

Examples:
  | speak language | result language | state  |
  | English        | Russian         | shown  |
  | Russian        | English         | hidden |
```

#### Scenario: The stress button acts on the text of the part

```gherkin
Given a Russian result is open as parts
And part 1 is open and its text box holds "Висел замок."
And the caret is just before the "о" of "замок"
When the user presses the stress button of the part
Then the text box of part 1 holds "Висел замо́к."
And part 1 is ticked
```

### Requirement: The stress shortcut
Ctrl+' on Windows and Linux, and Cmd+' on macOS, SHALL perform the **Stress action** while Speak's text box has the
keyboard focus and the language is a **stress language**, and while the text box of a **part** has it and the language of
the **result** is one. The shortcut SHALL be matched by where the key sits (the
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

#### Scenario: The shortcut works in a part

```gherkin
Given the Speak language is English
And a Russian result is open as parts
And part 1 is open and its text box holds "Висел замок."
And the caret is just before the "о" of "замок"
When the user presses the stress shortcut
Then the text box of part 1 holds "Висел замо́к."
```

### Requirement: Capitals count only where the engine reads them
Whether a capital vowel is a **capital mark** SHALL follow the engine's rule. The **Stress action** SHALL NOT change the
case of a capital the engine does not read as a stress: a name such as `МінОборони` in mid-sentence, or any letter of an
all-caps **word**. At a sentence start the engine reads such a capital as the stress, and the action treats it so. Where a
mark changes the style or the speed, a new piece of speech begins, so a **word** right after it is at a sentence start too. A
mark that repeats what is in force in its sentence, or that the model does not use, SHALL begin none.

#### Scenario Outline: Capitals in names and all-caps words

```gherkin
Given the Speak language is <language>
And the text box holds "<before>"
And the caret is just before the <vowel> of "<word>"
When the user presses the stress button
Then the stored text is "<after>"

Examples:
  | language  | before                             | vowel | word       | after                              |
  | Ukrainian | Лист від МінОборони.               | "і"   | МінОборони | Лист від Мі́нОборони.               |
  | Ukrainian | МінОборони повідомило.             | "і"   | МінОборони | Мі́ноборони повідомило.             |
  | Russian   | ЗАМОК                              | "А"   | ЗАМОК      | ЗА́МОК                              |
  | Ukrainian | [slow] МінОборони повідомило.      | "і"   | МінОборони | [slow] Мі́ноборони повідомило.      |
  | Ukrainian | Лист від [slow] МінОборони.        | "і"   | МінОборони | Лист від [slow] Мі́ноборони.        |
  | Ukrainian | [slow] Лист від [slow] МінОборони. | "і"   | МінОборони | [slow] Лист від [slow] Мі́нОборони. |
```

#### Scenario Outline: A mark begins a sentence only when the model uses it

```gherkin
Given the Speak language is Ukrainian
And the model in Style <does> use the mark "[whisper]"
And the text box holds "Лист від [whisper] МінОборони."
And the caret is just before the "і" of "МінОборони"
When the user presses the stress button
Then the stored text is "<after>"

Examples:
  | does     | after                          |
  | does     | Лист від [whisper] Мі́ноборони. |
  | does not | Лист від [whisper] Мі́нОборони. |
```
