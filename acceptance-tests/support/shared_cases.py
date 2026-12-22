"""The shared stress cases (design D2), which a pytest of the engine and a Rust test of the app read too.

Texts are compared code point for code point: normalizing would equate the Kelvin sign with `K` and join the
decomposed letters that some cases exist for.
"""

import json
import re
from collections.abc import Iterable
from pathlib import Path

CASES_FILE = Path(__file__).resolve().parents[2] / "engine" / "tests" / "stress_cases.json"
# A table cell loses its outer spaces, so a row's kind says how many stand before the example.
_LEADING_SPACES = re.compile(r"\b(\d+) leading spaces\b")


def load_cases(path: Path = CASES_FILE) -> list[dict]:
    assert path.is_file(), f"the shared stress cases are missing: {path}"
    return json.loads(path.read_text(encoding="utf-8"))


def mismatches(cases: list[dict], rows: Iterable[tuple[str, str]]) -> list[str]:
    """What keeps the cases from including each `(kind, example)` row; empty when they include them all."""
    problems = []
    for kind, example in rows:
        texts = [case["text"] for case in cases if case["kind"] == kind]
        if len(texts) != 1:
            problems.append(f'"{kind}": {len(texts)} cases have this kind, not one')
            continue
        text = texts[0]
        spaces = _LEADING_SPACES.search(kind)
        if spaces:
            expected = " " * int(spaces[1]) + example
            if text != expected:
                problems.append(f'"{kind}": the text is {text!a}, not {expected!a}')
        elif example not in text:
            problems.append(f'"{kind}": the text {text!a} does not contain {example!a}')
    return problems
