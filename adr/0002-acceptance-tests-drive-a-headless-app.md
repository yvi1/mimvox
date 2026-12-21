# 0002. Fork acceptance tests drive the real Speak view through a headless app driver

- Status: accepted
- Date: 2026-12-21
- Change: add-click-to-stress

## Context and Problem Statement

The fork uses spec-as-source: the fenced Gherkin in OpenSpec specs runs as acceptance tests with behave. Many
scenarios are about what the user sees and does in the desktop app's text box: drawn accents, the caret, double-click,
buttons, tooltips and captions. How should behave steps reach the app?

Constraints:

- The CI server has no window and no GPU.
- Rune's `--inspect-socket` needs a window and a GPU, and works on Unix only.
- The app's own UI tests already run the real view in Rune's headless runtime (`Runtime::with_text`) with the bundled
  fonts.
- `crates/desktop` is a binary-only crate.
- The acceptance suite, OpenSpec and agent folders must stay out of every pull request to `tarpetos/mimvox`.

## Considered Options

- A headless app driver: a Rust program in `acceptance-tests/driver/`, outside the Cargo workspace. It compiles the
  app's sources, runs the real view in `Runtime::with_text`, reads JSON commands on stdin and answers with JSON
  observations.
- A `#[cfg(test)]` bridge inside `crates/desktop`.
- Driving the real app through `--inspect-socket`.

## Decision Outcome

Chosen option: "a headless app driver", because:

- it runs on CI without a GPU;
- it exercises the real view and runtime;
- it lives entirely in the fork, so nothing has to be stripped from upstream pull requests.

Other scenarios reach the system directly:

- Engine scenarios import engine functions such as `normalize`.
- Data scenarios read the locale files and run the shared-case tests (ADR 0001).

### Consequences

- Good, because steps observe what a user would, on Linux CI: the stored text, the drawn text, the caret and
  selection, focus, the element tree, the clipboard, the saved text file and the text sent to the engine. macOS
  texts are covered by passing the platform.
- Good, because later spec-as-source changes reuse the driver and add commands to it.
- Bad, because the driver compiles the app's sources from outside. App refactors (module paths, view signatures) can
  break it, and it has to be kept in step when the fork rebases onto upstream.
- Bad, because the driver is not a real window. The OS keyboard-layout remap, fonts on each OS and ⌘-click on macOS
  stay manual checks.
- Bad, because nobody has yet shown that a binary-only crate's sources compile outside the workspace. A spike comes
  first. If it fails, the fallback is the `#[cfg(test)]` bridge, which then has to be kept out of upstream pull
  requests.
