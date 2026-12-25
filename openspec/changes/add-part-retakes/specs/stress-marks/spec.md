# stress-marks

## MODIFIED Requirements

### Requirement: A stress accent is ordinary text
The **Stress action** SHALL put a **stress accent**, a real U+0301 after the vowel, into the text that it edits, which for
Speak's own text box is the **stored text**. Speak's text box SHALL draw the **stored text** as it is, a typed `+` included. Copy and Cut SHALL put the **stored text** of the
selection on the clipboard, `speak-text.txt` SHALL hold the **stored text**, and Generate SHALL send the engine the
**stored text** with its outer spaces trimmed, all as before this change. In the text box of a **part** the accent SHALL be
ordinary text of the **part** in the same way: the box SHALL draw it, Copy and Cut SHALL give it, and Make again SHALL send
it. The text of a **part** SHALL NOT change the **stored text** or `speak-text.txt`.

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

#### Scenario: The engine gets the accent of a part

```gherkin
Given a Russian result is open as parts
And part 1 is open and its text box holds "Висел замок."
And the caret is just before the "о" of "замок"
When the user presses the stress button of the part
And the user makes part 1 again
Then the engine is asked to speak "Висел замо́к." for part 1
```

#### Scenario: A part does not touch Speak's saved text

```gherkin
Given the text box holds "Новый текст."
And a Russian result is open as parts
And part 1 is open
When the user changes the text of part 1 to "Висел замо́к."
Then speak-text.txt holds "Новый текст."
```
