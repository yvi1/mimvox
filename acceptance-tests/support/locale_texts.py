"""The app's locale files, read from disk: the app itself would show English for a text a locale lacks."""

import json
import re
from collections import Counter
from pathlib import Path

LOCALES_DIR = Path(__file__).resolve().parents[2] / "crates" / "desktop" / "locales"
LOCALE_CODES = ("en", "uk", "ru", "de", "fr", "es", "it", "ja", "zh-Hans", "pt-BR", "ko", "hi", "tr", "pl", "id", "cs")
# The stress button's tooltip and label are one text.
STRESS_TEXT_KEYS = ("speak.stress_button", "speak.stress_action", "speak.guide_stress_keys")
_PLACEHOLDER = re.compile(r"\{[^{}]*\}")


def locale_files(directory: Path | None = None) -> dict[str, Path]:
    """The file of each of the app's locales; fails unless the folder holds exactly these."""
    directory = directory or LOCALES_DIR
    files = {path.stem: path for path in directory.glob("*.json")}
    missing = [code for code in LOCALE_CODES if code not in files]
    unknown = sorted(set(files) - set(LOCALE_CODES))
    assert set(files) == set(LOCALE_CODES), (
        f"{directory} does not hold the {len(LOCALE_CODES)} locales of the app: missing {missing}, unknown {unknown}"
    )
    return {code: files[code] for code in LOCALE_CODES}


def stress_text_problems(files: dict[str, Path]) -> list[str]:
    """What keeps a locale from having each stress text with the English placeholders; empty when nothing does."""
    problems = []
    texts = {}
    for code in LOCALE_CODES:
        try:
            read = json.loads(files[code].read_text(encoding="utf-8"))
        except ValueError as e:
            read, why = None, str(e)
        else:
            why = "not an object of texts"
        # The app takes nothing from such a file and shows English throughout.
        if not isinstance(read, dict) or not all(isinstance(text, str) for text in read.values()):
            problems.append(f"{code}: the app cannot load the file: {why}")
            continue
        texts[code] = read
    for key in STRESS_TEXT_KEYS:
        english = texts.get("en", {}).get(key)
        for code, own in texts.items():
            text = own.get(key)
            if text is None:
                problems.append(f"{code}: {key} is missing")
            elif not text.strip():
                problems.append(f"{code}: {key} is empty")
            elif english is not None:
                found, expected = _PLACEHOLDER.findall(text), _PLACEHOLDER.findall(english)
                if Counter(found) != Counter(expected):
                    problems.append(f"{code}: {key} has the placeholders {found}, the English text {expected}")
    return problems
