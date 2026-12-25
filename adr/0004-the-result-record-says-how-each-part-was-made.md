# 0004. The result record says how each part was made

- Status: accepted
- Date: 2026-12-25
- Change: add-part-retakes

## Context and Problem Statement

Speak makes a text in parts and saves one file with a record beside it (`<stem>.result.json`). To make one part again so
that it matches the rest, Mimvox has to know how the result was made. The record had the voice, the language and the spoken
words with their times. It had neither the settings nor the original text of a part, whose style and speed marks and digits
are gone from the spoken words. Where should this be kept?

Constraints:

- What is not written when a result is made cannot be found later.
- Settings can fall back without a word: "auto" picks a model, OmniVoice reads for a missing HolosTTS.
- Older versions of Mimvox read the same files.

## Considered Options

- New fields in the result record: the settings as really used, and the original text of each part in its segment.
- A second file beside the record.
- The queue item, which holds the request of the last 500 finished items.

## Decision Outcome

Chosen option: "new fields in the result record", because:

- file and record already move, come back and go together;
- a result made through the HTTP API or MCP has no queue item;
- older versions ignore fields they do not know.

The record holds what was used, not what was asked for. Fields of today keep their name and meaning. A change that adds a
setting to Speak adds it to the record in the same change.

### Consequences

- Good, because any later feature can make a part of a result again without guessing.
- Good, because nothing has to be migrated: a result without the fields is known to be older.
- Bad, because results made before this change can never be opened as parts.
- Bad, because every new setting of Speak has one more place to go to, and a forgotten one makes takes that do not match.
- Bad, because records grow, and `outputs.list` reads each of them.
