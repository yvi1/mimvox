"""The locale check passes on the app's files and fails on each way a locale can lack a stress text."""

import json
import re
from types import SimpleNamespace

import pytest

import support.locale_texts
from pages.speak import action_line, guide_shortcut_line, stress_button_naming
from steps.locales import (
    every_locale_has_each_stress_text,
    locales_of_the_app,
    stress_texts_of_each_locale_are_checked,
)
from support.locale_texts import LOCALE_CODES, LOCALES_DIR, STRESS_TEXT_KEYS

ENGLISH = json.loads((LOCALES_DIR / "en.json").read_text(encoding="utf-8"))


@pytest.fixture
def locales(tmp_path, monkeypatch):
    """A folder of its own with the app's stress texts in each locale, which the steps then read."""
    for code in LOCALE_CODES:
        own = json.loads((LOCALES_DIR / f"{code}.json").read_text(encoding="utf-8"))
        write(tmp_path, code, {key: own[key] for key in STRESS_TEXT_KEYS})
    monkeypatch.setattr(support.locale_texts, "LOCALES_DIR", tmp_path)
    return tmp_path


def write(folder, code, texts):
    (folder / f"{code}.json").write_text(json.dumps(texts, ensure_ascii=False), encoding="utf-8")


def change(folder, code, key, make):
    """Rewrites one text of one locale; `make` gives None to leave the key out."""
    texts = json.loads((folder / f"{code}.json").read_text(encoding="utf-8"))
    text = make(texts.pop(key))
    write(folder, code, texts if text is None else {**texts, key: text})


def run_steps():
    context = SimpleNamespace()
    locales_of_the_app(context)
    stress_texts_of_each_locale_are_checked(context)
    every_locale_has_each_stress_text(context)


def problems():
    with pytest.raises(AssertionError) as failed:
        run_steps()
    return str(failed.value).splitlines()


def test_the_apps_locales_pass():
    run_steps()


def test_the_unchanged_copy_passes(locales):
    run_steps()


def test_the_locales_are_those_the_app_builds_in():
    source = (LOCALES_DIR.parent / "src" / "i18n.rs").read_text(encoding="utf-8")
    assert sorted(re.findall(r'include_str!\("\.\./locales/([^"]+)\.json"\)', source)) == sorted(LOCALE_CODES)


def test_the_keys_are_those_of_the_texts_the_specs_name():
    named = [stress_button_naming("{keys}"), action_line("{keys}"), guide_shortcut_line("{keys}")]
    assert [ENGLISH[key] for key in STRESS_TEXT_KEYS] == named


@pytest.mark.parametrize("code", LOCALE_CODES)
def test_a_missing_locale_file_fails(locales, code):
    (locales / f"{code}.json").unlink()
    with pytest.raises(AssertionError, match=rf"missing \['{code}'\], unknown \[\]"):
        run_steps()


def test_a_locale_the_app_does_not_have_fails(locales):
    write(locales, "sv", {})
    with pytest.raises(AssertionError, match=r"missing \[\], unknown \['sv'\]"):
        run_steps()


@pytest.mark.parametrize("code", LOCALE_CODES)
@pytest.mark.parametrize("key", STRESS_TEXT_KEYS)
def test_a_missing_key_fails_despite_the_english_text(locales, code, key):
    change(locales, code, key, lambda _text: None)
    assert problems() == [f"{code}: {key} is missing"]


@pytest.mark.parametrize("key", STRESS_TEXT_KEYS)
@pytest.mark.parametrize("empty", ["", "  \n\u3000"])
def test_an_empty_text_fails(locales, key, empty):
    change(locales, "ja", key, lambda _text: empty)
    assert problems() == [f"ja: {key} is empty"]


@pytest.mark.parametrize("key", STRESS_TEXT_KEYS)
@pytest.mark.parametrize(
    ("replacement", "found"),
    [
        ("Ctrl+'", "[]"),
        ("｛keys｝", "[]"),
        ("{key}", "['{key}']"),
        ("{ keys }", "['{ keys }']"),
        ("{keys} {word}", "['{keys}', '{word}']"),
        ("{keys} {keys}", "['{keys}', '{keys}']"),
    ],
)
def test_other_placeholders_fail(locales, key, replacement, found):
    change(locales, "de", key, lambda text: text.replace("{keys}", replacement))
    assert problems() == [f"de: {key} has the placeholders {found}, the English text ['{{keys}}']"]


@pytest.mark.parametrize("key", STRESS_TEXT_KEYS)
def test_a_text_the_english_locale_lacks_fails(locales, key):
    change(locales, "en", key, lambda _text: None)
    assert problems() == [f"en: {key} is missing"]


@pytest.mark.parametrize(
    "content",
    ['{"speak.stress_button": ', '["speak.stress_button"]', '{"speak.title": 1}', "\ufeff{}"],
)
def test_a_file_the_app_cannot_load_fails(locales, content):
    (locales / "pl.json").write_text(content, encoding="utf-8")
    (first, *rest) = problems()
    assert first.startswith("pl: the app cannot load the file: ")
    assert not rest


def test_every_problem_is_reported(locales):
    change(locales, "cs", STRESS_TEXT_KEYS[0], lambda _text: None)
    change(locales, "uk", STRESS_TEXT_KEYS[1], lambda _text: "")
    assert problems() == [f"cs: {STRESS_TEXT_KEYS[0]} is missing", f"uk: {STRESS_TEXT_KEYS[1]} is empty"]
