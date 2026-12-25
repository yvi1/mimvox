# 0006. Acceptance tests run the engine's real rules on a fake voice

- Status: accepted
- Date: 2026-12-25
- Change: add-part-retakes

## Context and Problem Statement

ADR 0002 has the acceptance tests drive the app through a headless driver, with a fake engine behind it that records
requests and answers with canned data. Making parts again is mostly rules of the engine: what a record holds, which results
open, how takes are kept, how sound is joined and which licence it gets. How should scenarios reach these rules, on a
server without a GPU and without models?

## Considered Options

- The fake engine calls the engine's own modules and fakes only the speech.
- The fake engine gets its own small version of the rules.
- Two suites: the app against canned answers, the engine on its own.

## Decision Outcome

Chosen option: "the fake engine calls the engine's own modules", because:

- a second version of the rules would only test itself;
- one scenario can go from a press in the app to the samples in the saved file.

The fake voice is a tone whose length and pitch follow from the text, so a scenario can tell sounds apart. This extends ADR
0002, which stays in force.

### Consequences

- Good, because the scenarios check the rules that ship.
- Good, because later changes to results, books or Edit can use the same way.
- Bad, because the suite needs the engine's Python packages, and a change inside the engine can break the fake voice.
- Bad, because a tone says nothing about how speech sounds: pace, loudness and joins stay checks by ear.
