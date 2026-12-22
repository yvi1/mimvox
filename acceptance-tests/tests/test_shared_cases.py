import json

import pytest

from support.shared_cases import load_cases, mismatches

ROWS = [("a combining acute", "му\u0301ка"), ("a name after 21 leading spaces", "Мін.")]


def case(kind, text):
    return {"kind": kind, "text": text}


def test_a_missing_file_fails(tmp_path):
    with pytest.raises(AssertionError, match="shared stress cases are missing"):
        load_cases(tmp_path / "stress_cases.json")


def test_escaped_characters_are_loaded_as_themselves(tmp_path):
    path = tmp_path / "stress_cases.json"
    path.write_text(json.dumps([case("k", "он\ue000+а")]), encoding="utf-8")
    assert load_cases(path) == [case("k", "он\ue000+а")]


def test_cases_that_include_every_row_pass():
    cases = [
        case("a combining acute", "Тут му\u0301ка."),
        case("a name after 21 leading spaces", " " * 21 + "Мін."),
        case("an extra case", "мука"),
    ]
    assert mismatches(cases, ROWS) == []


@pytest.mark.parametrize("count", [0, 2])
def test_a_kind_needs_one_case(count):
    problems = mismatches([case("a combining acute", "му\u0301ка")] * count, ROWS[:1])
    assert problems == [f'"a combining acute": {count} cases have this kind, not one']


@pytest.mark.parametrize(
    ("example", "text"),
    [
        ("[\u212a EY1]", "[K EY1]"),
        ("м+и\u0300р", "м+\u045dр"),
        ("он\ue000+а", "он+а"),
        ("пла\u2011ка", "пла-ка"),
    ],
)
def test_a_look_alike_text_does_not_contain_the_example(example, text):
    assert len(mismatches([case("k", text)], [("k", example)])) == 1


@pytest.mark.parametrize("text", ["Мін.", " " * 20 + "Мін.", " " * 22 + "Мін.", " " * 21 + "Мін. ", "а" + " " * 21])
def test_the_leading_spaces_row_needs_exactly_its_spaces(text):
    assert len(mismatches([case(ROWS[1][0], text)], ROWS[1:])) == 1
