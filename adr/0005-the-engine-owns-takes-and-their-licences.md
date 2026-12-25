# 0005. The engine owns takes and decides about their licences

- Status: accepted
- Date: 2026-12-25
- Change: add-part-retakes

## Context and Problem Statement

New takes of a part stay with their result until the user saves or deletes them, also after a restart. Which take is
chosen, which was played and which text was changed have to stay too. Each take was made in Personal mode or under a licence,
and Personal sound must never end up in a file marked as licensed. Who keeps this state, and who checks the licences?

Constraints:

- The app and the engine are two processes, and the engine restarts when the mode changes.
- The engine can be asked by others than the app.
- `<data>/tmp` is emptied at every engine start; users open and copy `<data>/outputs`.

## Considered Options

- The engine keeps sound and state in `<data>/takes/<stem of the result>/`, as the only reader and writer.
- The engine keeps the sound, the app keeps the state in its own files.
- The app keeps everything and hands files to the engine to join.

## Decision Outcome

Chosen option: "the engine keeps sound and state", because:

- the engine refuses Personal sound in Commercial mode today, for files and books, and needs the licence of each take for it;
- a result, its takes and their state can be deleted together, in one place;
- with one writer nothing can disagree after a crash.

The app sends what the user did and shows what the engine answers. The licence of joined sound always comes from
`licence.joined` over its sources, never from the mode at that moment.

### Consequences

- Good, because no path through the app can mark Personal sound as licensed.
- Good, because the acceptance tests can check the rules without the app.
- Bad, because every choice and every changed text goes to the engine, and an engine that is not running delays it.
- Bad, because the data folder has one more folder that grows until the user saves or deletes.
