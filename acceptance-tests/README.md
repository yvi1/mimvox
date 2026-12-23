# Acceptance tests

This folder exists only in the fork `yvi1/mimvox`. It is never part of a pull request to `tarpetos/mimvox`: keep it
out of every branch that goes upstream, together with `openspec/` and the agent folders.

The suite runs the Gherkin specs of `openspec/` as executable acceptance tests with
[behave](https://behave.readthedocs.io), against a headless build of the app's Speak screen. Stack: Python
(`stack: python` in `openspec/config.yaml`).

## What you need

- [uv](https://docs.astral.sh/uv/), which installs the Python packages of `pyproject.toml` (Python 3.12 or newer).
- The Rust toolchain (`cargo` on `PATH`): the suite builds the driver on every run.
- Node.js with `npx`, for the spec lint only.

The first build of the driver downloads and compiles the app's dependencies (Rune, winit and the rest), which takes
several minutes. Later builds are incremental. Without network access, build from the local cache:

```sh
MIMVOX_DRIVER_OFFLINE=1 uv run --offline python run_acceptance.py
```

`MIMVOX_DRIVER_OFFLINE=1` adds `--offline` to the driver's `cargo build` and to the shared-case runs below;
`--offline` is for uv.

## Run the suite

From this folder:

```sh
uv run python run_acceptance.py
```

The script extracts the Gherkin from every `openspec/**/spec.md` into `.extracted/`, composes the effective spec (every
source-of-truth spec with every active change applied, nothing from `openspec/changes/archive/`) and runs behave on it.
Plain `behave` refuses to start; always use the script. Arguments the script does not know go to behave:

| Command | What it does |
| --- | --- |
| `uv run python run_acceptance.py` | Runs the effective spec. |
| `uv run python run_acceptance.py --specs` | Runs only `openspec/specs/`, as it is, without active changes (regression run). |
| `uv run python run_acceptance.py --print-locations` | Extracts, then prints the `.feature` files that would run. |
| `uv run python run_acceptance.py --dry-run` | Checks every step against the step definitions without running them; undefined steps are listed with snippets. |
| `uv run python run_acceptance.py --name "<scenario name>"` | Runs the scenarios whose name matches. |

A run is green when every scenario passes with no pending and no undefined step.

## Lint the specs

```sh
uv run python run_acceptance.py --lint
```

This extracts the specs and runs the pinned `gherkin-lint@4.2.4` over `.extracted/` with `.gherkin-lintrc`. The line
numbers it prints are valid in the source `spec.md` files. No output and exit code 0 mean no findings.

## The harness tests

The helpers and the driver have their own pytest tests in `tests/`:

```sh
uv run pytest
```

Lint and format the Python code with the version CONTRIBUTING.md names: `uvx ruff@0.17.5 format --check . && uvx
ruff@0.17.5 check .`. The runner files `extract_gherkin.py`, `openspec_effective_spec.py` and `run_acceptance.py` are
copies from the `acceptance-test-authoring` skill and are excluded from ruff.

## The HTML report

Every run writes `reports/behave-report.html`, also a `--dry-run`, and also when the driver could not be built: a failed
build then fails each scenario with the cargo error, so the report is never empty. The formatter is
`support/html_report.py`: `behave-html-formatter` with totals that count the scenarios under Rules, and the reason under
each scenario that ended in an error. `reports/` and `.extracted/` are generated: they are ignored (see `.gitignore`
here) and never edited by hand.

## How the driver is built

Specs are the source, so the step definitions never touch the window. They talk to the **headless app driver**
in `driver/`, a Rust program (`mimvox-acceptance-driver`) that runs the app's real Speak view without a window or a GPU.

- It has its own empty `[workspace]`, so the root `Cargo.toml` stays as it is. It compiles the desktop app's sources
  through `#[path]` modules, with the app's dependencies and the root manifest's patches (the vendored Rune and winit).
  When `crates/desktop` gains a direct dependency or a module, `driver/Cargo.toml` and its modules follow.
- `environment.py` builds it once (`cargo build`, in `support/driver_process.py`) and starts one driver process per
  scenario, so no scenario sees the state of another.
- The runner talks to it with one JSON object per line: commands on stdin, answers on stdout. A command answers once
  the app has settled. `support/app_driver.py` is the Python client; it names what a user does (set the language, place
  a caret, press keys, click, paste, undo) and what a user sees (the stored text, the drawn text of the text box and
  of every caption, the caret and selection, the element tree, the accessibility tree a screen reader gets, the tooltip
  on show, the clipboard, `speak-text.txt`, what the engine was asked to speak).
- A check that a text is shown scrolls to it with the wheel first, then takes it only if all of it can be read: not cut
  with an ellipsis, inside its box, and the box inside what the clips and the window leave.
- `support/letters.py` turns "the "у" of "мука"" into byte ranges of the stored text, which is what the text box
  shows: a typed `+` is a character of its own, and an accented vowel is the vowel and its acute.
  `support/keyboards.py` holds the table of what a window sends for the apostrophe key on each platform and keyboard
  layout. `Given the app runs on <platform>` sets the app's platform value and, where the screen has the stress button,
  reads it back from the keys the button names; `Given the keyboard layout is <layout>` only chooses the row of the table, as the app learns a layout
  from nothing but the keys it gets.
- A shortcut reaches the app as a window delivers it: the physical key with the layout's logical event (none for a
  dead key), the modifiers of the scenario's platform on both, and the release. The window's own remap of a key that
  types a non-ASCII letter is in the table, not run, so real keyboards are still checked by hand.
- The app's real engine client talks to a recording fake engine (`driver/fake_engine/`), run with the Python that runs
  the suite, so no model, no runtime folder and no network are needed.

## The shared stress cases

The scenario on `engine/tests/stress_cases.json` needs no driver. `support/shared_case_runs.py` runs, from the
repository root, the engine's `pytest` in the root project and the app's `cargo test`. The `When` step fails unless each
checked every case, the `Then` step unless each also passed:

- the engine: `engine/tests/test_stress_cases.py`, counted from pytest's JUnit report;
- the app: the one test `ui::stress::tests::shared_cases` of the desktop crate. It checks every case, prints
  `shared stress cases checked: <count>` and only then fails on any mismatch.

## The forms each speech model gets

The scenario on a `+` and an acute asks the engine itself: `support/engine_forms.py` runs `prepare_in_engine.py` from
the repository root with the root project's Python, which calls `normalize` with every backend name of
`backends.all_backends()`, and with none. An engine that cannot be imported or cannot prepare a text fails the `When`
step. The `Then` step fails for every backend, by name, whose two texts differ or are empty.

## The locale files

The scenario on the stress texts needs no driver either. `support/locale_texts.py` reads the 16 files of
`crates/desktop/locales/` itself, since the app would show the English text where a locale lacks one. It fails on a
missing or unknown locale file, a file the app cannot load, and a stress text that is missing, empty or with other
placeholders than the English one.

## Isolation

A driver run never touches the user's draft, settings, clipboard or models. Before it builds the app's state, the driver
(`driver/src/isolation.rs`):

- makes a new folder `mimvox-driver-<pid>-<time>` in the system temporary folder and sets `MIMVOX_DATA` to its `data`
  subfolder;
- points `XDG_DATA_HOME`, `XDG_CONFIG_HOME`, `XDG_CACHE_HOME` and `XDG_STATE_HOME` inside the same folder, so the
  pointer file, caches and desktop entries stay there too;
- sets `MIMVOX_LANG=en`, so the screens are English whatever the language of the machine;
- gives the runtime its own in-memory clipboard;
- stops, with an error, if the app's own answer for its data folder is not the temporary one.

The whole window is live, so the driver presses only the text box's own controls: Generate, Clear, Undo, Redo, the
Stress button and Marks with its items (`driver/src/input.rs`). It refuses the rest, such as the version button, which
asks GitHub for the releases, or a control that opens a file dialog or the file manager. With the focus on one of those,
only Tab and Escape go through. A scenario that needs another control adds it to the list once it is known to stay
inside the run. `MIMVOX_DRIVER_OFFLINE=1` is about cargo and uv only, not about what a run may reach.

The driver removes the folder when it quits. If it was killed, `DriverProcess.stop` ends its process group (with the
fake engine) and removes a folder of that name and place.

## Layout

| Path | What it holds |
| --- | --- |
| `run_acceptance.py`, `extract_gherkin.py`, `openspec_effective_spec.py` | The runner: extraction and composition. |
| `environment.py` | behave hooks: build the driver once, start and stop one per scenario. |
| `behave.ini` | The report formatters and output files. |
| `steps/`, `pages/` | Step definitions and page objects; steps hold no selectors, only intent. |
| `support/` | The driver process, the driver client, the letter locator, the keyboard table, the shared stress cases and their runs, the engine's forms, the locale texts, the HTML formatter. |
| `driver/` | The headless app driver and its fake engine. |
| `tests/` | pytest tests of the harness. |
| `.gherkin-lintrc` | The pinned lint rules. |
