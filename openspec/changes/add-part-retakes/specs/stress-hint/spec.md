# stress-hint

## MODIFIED Requirements

### Requirement: The stress hint shows for every stress language
Under Style → Language, Speak SHALL show the **stress hint** when the language is a **stress language**, in Text mode
and in Book mode, with an example **word** in that language: `м+ука` for Russian, `співак+ом` for Ukrainian and
`з+амак` for Belarusian. With Exact Ukrainian stress on, Speak SHALL show the exact-stress caption instead, as today.
The wording of both captions SHALL stay as it is. Other languages SHALL show no **stress hint**.
While the **parts view** is open, the language and the stress reading of the **result** SHALL decide instead of Speak's own.

#### Scenario Outline: The hint for each stress language and mode

```gherkin
Given the app's language is English
And the Speak language is <language>
And exact Ukrainian stress is off
And Speak is in <mode> mode
Then the stress hint reads "Wrong stress? Type + before the stressed vowel: <example>."

Examples:
  | language   | mode | example   |
  | Russian    | Text | м+ука     |
  | Russian    | Book | м+ука     |
  | Ukrainian  | Text | співак+ом |
  | Belarusian | Text | з+амак    |
  | Belarusian | Book | з+амак    |
```

#### Scenario: Exact Ukrainian stress keeps its caption

```gherkin
Given the app's language is English
And the Speak language is Ukrainian
And exact Ukrainian stress is on
Then the stress hint reads "A + before a vowel changes a word's stress: співак+ом."
```

#### Scenario: No hint in another language

```gherkin
Given the Speak language is English
Then no stress hint is shown
```

#### Scenario: The hint follows the result in the parts view

```gherkin
Given the app's language is English
And the Speak language is English
And a Russian result is open as parts
Then the stress hint reads "Wrong stress? Type + before the stressed vowel: м+ука."
```

### Requirement: The action line names the Stress action in Text mode
In Text mode, when the language is a **stress language**, Speak SHALL show the **action line** right after the
**stress hint** (or the exact-stress caption). The **action line** SHALL name the **stress shortcut** with the
platform's keys: Ctrl+' on Windows and Linux, Cmd+' on macOS. Book mode and
other languages SHALL show no **action line**. The **parts view** SHALL show it when the language of the **result** is a
**stress language**.

#### Scenario Outline: The action line names the platform's keys

```gherkin
Given the app's language is English
And the app runs on <platform>
And the Speak language is Russian
And Speak is in Text mode
Then the action line names "<keys>"

Examples:
  | platform | keys   |
  | Windows  | Ctrl+' |
  | Linux    | Ctrl+' |
  | macOS    | Cmd+'  |
```

#### Scenario: The action line also shows with exact Ukrainian stress

```gherkin
Given the Speak language is Ukrainian
And exact Ukrainian stress is on
And Speak is in Text mode
Then the action line is shown
```

#### Scenario Outline: No action line where there is no Stress action

```gherkin
Given the Speak language is <language>
And Speak is in <mode> mode
Then no action line is shown

Examples:
  | language | mode |
  | Russian  | Book |
  | English  | Text |
```

#### Scenario Outline: The action line follows the result in the parts view

```gherkin
Given the Speak language is <speak language>
And a <result language> result is open as parts
Then the action line is <state> in the parts view

Examples:
  | speak language | result language | state     |
  | English        | Russian         | shown     |
  | Russian        | English         | not shown |
```

### Requirement: The guide teaches the Stress action
The Word stress section of the guide under **Marks** SHALL keep its two lines as they are. When the Speak language is a
**stress language**, it SHALL add one line that names the **stress shortcut** with the platform's keys and says that it
also fixes a **word** Exact Ukrainian stress got wrong. In another language the section SHALL NOT name the shortcut. While the
**parts view** is open, the language of the **result** SHALL decide.

#### Scenario: The guide names the shortcut in a stress language

```gherkin
Given the app's language is English
And the app runs on Windows
And the Speak language is Ukrainian
When the user opens the guide under Marks
Then its Word stress section names "+", a capital vowel, the acute accent and "Ctrl+'"
```

#### Scenario: The guide names no shortcut in another language

```gherkin
Given the app's language is English
And the app runs on Windows
And the Speak language is English
When the user opens the guide under Marks
Then its Word stress section does not name "Ctrl+'"
```

#### Scenario: The guide follows the result in the parts view

```gherkin
Given the app's language is English
And the app runs on Windows
And the Speak language is English
And a Russian result is open as parts
And part 1 is open
When the user opens the guide under Marks of the part
Then its Word stress section names "+", a capital vowel, the acute accent and "Ctrl+'"
```
