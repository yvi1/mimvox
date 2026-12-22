"""The letter locator: "the "у" of "мука"" as bytes of the stored text, with the word rules of design D2."""

import importlib.util
import unicodedata
from pathlib import Path

import pytest

from support.letters import LocatorError, draw, locate, locate_fragment

ENGINE_STRESS = Path(__file__).resolve().parents[2] / "engine/src/mimvox_engine/backends/omnivoice_stress.py"
ACUTE = "\u0301"
GRAVE = "\u0300"
HELD = "\ue000"


def picked(stored, span):
    """The stored text under a span of bytes."""
    return stored.encode()[span.start : span.end].decode()


def test_a_letter_of_a_plain_word_is_its_bytes():
    span = locate("мука", '"у"', "мука")
    assert (span.start, span.end) == (2, 4)


def test_the_bytes_count_utf8_not_characters():
    stored = "Настоящая мука."
    span = locate(stored, '"у"', "мука")
    assert picked(stored, span) == "у"
    assert span.start == len("Настоящая м".encode())


def test_a_bare_letter_means_the_same_as_a_quoted_one():
    assert locate("мука", "у", "мука") == locate("мука", '"у"', "мука")


@pytest.mark.parametrize(
    ("stored", "taken"),
    [
        ("м+ука", "+у"),
        ("му" + ACUTE + "ка", "у" + ACUTE),
        ("м+у" + ACUTE + "ка", "+у" + ACUTE),
        ("м+у" + GRAVE + "ка", "+у" + GRAVE),
        ("м+у´ка", "+у´"),
        ("м+уˊка", "+уˊ"),
    ],
)
def test_a_drawn_accent_is_the_stored_vowel_with_its_plus_and_marks(stored, taken):
    span = locate(stored, '"у́"', "му́ка")
    assert picked(stored, span) == taken


def test_the_vowel_alone_of_a_drawn_accent_is_the_same_stored_range():
    assert locate("м+ука", '"у"', "му́ка") == locate("м+ука", '"у́"', "му́ка")


def test_a_letter_beside_a_drawn_accent_is_its_own_bytes():
    stored = "м+ука"
    assert picked(stored, locate(stored, '"м"', "му́ка")) == "м"
    assert picked(stored, locate(stored, '"а"', "му́ка")) == "а"


def test_a_word_with_a_drawn_accent_spans_its_whole_stored_word():
    stored = "Настоящая м+ука."
    assert picked(stored, locate_fragment(stored, "му́ка")) == "м+ука"


def test_a_word_of_the_text_with_a_drawn_accent_elsewhere():
    stored = "Настоящая м+ука."
    assert picked(stored, locate(stored, '"Настоящая"', "Настоящая му́ка.")) == "Настоящая"


def test_a_fragment_of_several_letters():
    assert picked("мука", locate("мука", '"му"', "мука")) == "му"


def test_the_drawn_text_is_what_the_word_must_match_not_the_stored_one():
    with pytest.raises(LocatorError, match="draws"):
        locate("м+ука", '"у"', "мука")


def test_a_plus_is_plain_text_where_the_language_draws_nothing():
    stored = "м+ука"
    assert picked(stored, locate(stored, '"у"', "м+ука", stress_language=False)) == "у"
    assert picked(stored, locate(stored, '"+"', "м+ука", stress_language=False)) == "+"
    with pytest.raises(LocatorError):
        locate(stored, '"у"', "му́ка", stress_language=False)


@pytest.mark.parametrize(
    ("ordinal", "taken"),
    [("first", "е"), ("second", "е")],
)
def test_first_and_second_of_a_letter(ordinal, taken):
    stored = "Фено" + ACUTE + "ме" + ACUTE + "н"
    first = locate(stored, f'{ordinal} "е"', stored)
    assert picked(stored, first) == taken
    assert first.start == (len("Ф".encode()) if ordinal == "first" else len(("Фено" + ACUTE + "м").encode()))


def test_last_of_a_letter():
    stored = "співаком"
    span = locate(stored, 'last "о"', stored)
    assert picked(stored, span) == "о"
    assert span.end == len(stored.encode()) - len("м".encode())


def test_a_letter_that_occurs_twice_needs_an_ordinal():
    with pytest.raises(LocatorError, match="occurs 2 times"):
        locate("мама", '"а"', "мама")


def test_there_is_no_third_of_a_letter_that_occurs_twice():
    with pytest.raises(LocatorError):
        locate("мама", 'third "а"', "мама")


def test_the_fourth_vowel_of_a_word_with_graves_and_an_acute():
    stored = "а" + GRAVE + "втомо" + GRAVE + "того" + ACUTE + "нщих"
    span = locate(stored, "fourth vowel", stored)
    assert picked(stored, span) == "о"
    assert stored.encode()[: span.start].decode() == "а" + GRAVE + "втомо" + GRAVE + "т"


def test_a_vowel_counts_with_its_accents_as_one():
    stored = "Фено" + ACUTE + "ме" + ACUTE + "н"
    assert picked(stored, locate(stored, "second vowel", stored)) == "о" + ACUTE
    assert picked(stored, locate(stored, "third vowel", stored)) == "е" + ACUTE
    assert picked(stored, locate(stored, "last vowel", stored)) == "е" + ACUTE


def test_the_fourth_vowel_counts_a_drawn_accent_once():
    stored = "а" + GRAVE + "втомо" + GRAVE + "т+огонщих"
    assert (
        picked(stored, locate(stored, "fourth vowel", "а" + GRAVE + "втомо" + GRAVE + "то" + ACUTE + "гонщих")) == "+о"
    )


def test_there_is_no_fifth_vowel_in_a_word_of_four():
    with pytest.raises(LocatorError):
        locate("мука", "fifth vowel", "мука")


def test_a_letter_with_a_grave():
    stored = "а" + GRAVE + "втомо" + GRAVE + "того" + ACUTE + "нщих"
    span = locate(stored, '"а' + GRAVE + '"', stored)
    assert (span.start, span.end) == (0, len(("а" + GRAVE).encode()))


def test_a_fragment_spans_several_engine_words():
    stored = "пла" + GRAVE + "щ\u2011пала" + ACUTE + "тка"
    span = locate(stored, '"а' + GRAVE + '"', stored)
    assert stored.encode()[: span.start].decode() == "пл"
    assert locate_fragment(stored, stored) == type(span)(0, len(stored.encode()))
    assert picked(stored, locate(stored, '"а' + ACUTE + '"', stored)) == "а" + ACUTE


def test_a_fragment_inside_a_text_of_several_words():
    stored = "Настоящая пла" + GRAVE + "щ\u2011пала" + ACUTE + "тка."
    taken = locate_fragment(stored, "пла" + GRAVE + "щ\u2011пала" + ACUTE + "тка")
    assert picked(stored, taken) == "пла" + GRAVE + "щ\u2011пала" + ACUTE + "тка"


def test_a_word_starting_with_a_digit():
    stored = "2угол"
    assert picked(stored, locate(stored, '"у"', "2угол")) == "у"
    assert picked(stored, locate(stored, '"о"', "2угол")) == "о"
    assert locate(stored, '"у"', "2угол").start == 1


def test_the_vowel_after_a_digit_is_drawn_when_a_later_plus_stresses_the_word():
    stored = "2уг+ол"
    assert picked(stored, locate(stored, '"о́"', "2уго́л")) == "+о"
    assert picked(stored, locate(stored, '"у"', "2уго́л")) == "у"


def test_a_plus_after_a_digit_stays_a_plus():
    stored = "2+угол"
    assert picked(stored, locate(stored, '"у"', "2+угол")) == "у"


def test_a_one_letter_capital_word_is_not_drawn_and_can_be_located():
    stored = "+О"
    assert picked(stored, locate(stored, '"О"', "+О")) == "О"
    assert picked("О", locate("О", '"О"', "О")) == "О"


def test_a_word_inside_a_longer_one_is_not_the_context():
    stored = "замука мука"
    span = locate(stored, '"у"', "мука")
    assert span.start == len("замука м".encode())


KELVIN = "\u212a"
BREVE = "\u0306"


def test_a_latin_letter_beside_a_word_ends_it_as_it_ends_the_engines_word():
    stored = "он+а" + KELVIN + "."
    assert unicodedata.normalize("NFC", stored).startswith("он+аK")
    assert picked(stored, locate_fragment(stored, "она" + ACUTE)) == "он+а"
    assert picked(stored, locate(stored, '"а' + ACUTE + '"', "она" + ACUTE)) == "+а"


@pytest.mark.parametrize(
    ("stored", "fragment", "before", "taken"),
    [
        ("он+а" + HELD + "X.", "она" + ACUTE, "", "он+а"),
        ("он+а" + HELD + HELD + KELVIN, "она" + ACUTE, "", "он+а"),
        ("X" + HELD + "она.", "она", "X" + HELD, "она"),
    ],
)
def test_a_held_character_does_not_join_a_word_to_a_letter_of_another_word(stored, fragment, before, taken):
    span = locate_fragment(stored, fragment)
    start = len(before.encode())
    assert (span.start, span.end) == (start, start + len(taken.encode()))


@pytest.mark.parametrize(
    ("stored", "part"),
    [
        ("он" + HELD + "+а.", "он"),
        ("он" + HELD + "+а.", "а" + ACUTE),
        ("он" + HELD + HELD + "+а.", "он" + HELD),
        ("он" + HELD + ACUTE + ".", "он"),
    ],
)
def test_a_held_character_inside_a_word_does_not_end_it(stored, part):
    with pytest.raises(LocatorError, match="no "):
        locate_fragment(stored, part)


def test_a_word_with_a_held_character_inside_it_is_one_context():
    stored = "Это он" + HELD + "+а."
    span = locate_fragment(stored, "он" + HELD + "а" + ACUTE)
    assert picked(stored, span) == "он" + HELD + "+а"


def test_a_word_inside_a_longer_one_of_other_letters_is_not_the_context():
    stored = "other the"
    span = locate(stored, '"e"', "the", stress_language=False)
    assert span.start == len("other th")


@pytest.mark.parametrize(
    ("stored", "taken"),
    [
        ("у" + BREVE + "ха", "а"),
        ("и" + BREVE + "ра", "а"),
        ("ў" + "ха", "а"),
        ("е" + "\u0308" + "ж", "е" + "\u0308"),
        ("м" + HELD + "ука", "у"),
    ],
)
def test_the_first_vowel_is_the_first_the_engine_reads_as_one(stored, taken):
    assert picked(stored, locate(stored, "first vowel", stored)) == taken


def test_a_context_that_occurs_twice_is_ambiguous():
    with pytest.raises(LocatorError, match="occurs 2 times"):
        locate("мука и мука", '"у"', "мука")


def test_a_letter_is_not_found_in_a_word_that_has_none():
    with pytest.raises(LocatorError, match='no "ы" in'):
        locate("мука", '"ы"', "мука")


def test_an_unknown_ordinal_is_not_a_descriptor():
    with pytest.raises(LocatorError):
        locate("мука", "fourth vowel of", "мука")


DISPLAY = [
    ("м+ука", "му" + ACUTE + "ка"),
    ("співак+ом", "співако" + ACUTE + "м"),
    ("з+амак", "за" + ACUTE + "мак"),
    ("м+у" + ACUTE + "ка", "му" + ACUTE + "ка"),
    ("м+у´ка", "му" + ACUTE + "ка"),
    ("м+у" + GRAVE + "ка", "му" + ACUTE + "ка"),
    ("2уг+ол", "2уго" + ACUTE + "л"),
    ("он" + HELD + "+а.", "он" + HELD + "а" + ACUTE + "."),
    ("Він п’+є.", "Він п’є" + ACUTE + "."),
    ("м'+ясо", "м'я" + ACUTE + "со"),
    ("+он", "о" + ACUTE + "н"),
    ("ЗАМ+ОК", "ЗАМО" + ACUTE + "К"),
    ("м+е" + "\u0308" + "д", "мё" + ACUTE + "д"),
]


@pytest.mark.parametrize(("stored", "shown"), DISPLAY)
def test_the_drawn_text_of_a_stress_language(stored, shown):
    assert draw(stored).text == shown


AS_TYPED = [
    "2+угол",
    "a+b",
    "a+угол",
    "замОк",
    "му" + ACUTE + "ка",
    "+О",
    "м+ѝр",
    "м+и" + GRAVE + "р",
    "+у\u0306",
    "+ў",
    "2" + HELD + "+угол",
    "співако´м",
]


@pytest.mark.parametrize("stored", AS_TYPED)
def test_text_the_engine_reads_no_stress_from_is_drawn_as_typed(stored):
    assert draw(stored).text == stored


def test_a_language_that_is_not_a_stress_language_draws_everything_as_typed():
    assert draw("м+ука", stress_language=False).text == "м+ука"


def test_every_character_of_the_drawn_text_maps_into_the_stored_text():
    stored = "Он п’+є мо" + GRAVE + "+я, и м+у" + ACUTE + "ка"
    drawn = draw(stored)
    assert len(drawn.text) == len(drawn.spans)
    assert all(0 <= s <= e <= len(stored) for s, e in drawn.spans)


@pytest.fixture(scope="module")
def engine():
    spec = importlib.util.spec_from_file_location("omnivoice_stress", ENGINE_STRESS)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


CROSS_CHECK = [
    "м+ука",
    "2+угол и 2уг+ол",
    "a+угол м'+ясо",
    "+О и +он и ЗАМ+ОК",
    "м+и" + GRAVE + "р и м+у" + GRAVE + "ка",
    "он" + HELD + "+а и 2" + HELD + "+угол",
    "[B EY1 S] Лист від М+інОборони.",
    "п’+є, мо" + GRAVE + "+я, сп+івак+ом",
]


@pytest.mark.parametrize("stored", CROSS_CHECK)
def test_the_drawn_accents_are_the_stressed_vowels_the_engine_reads_from_a_plus(engine, stored):
    drawn_vowels = stored.count("+") - draw(stored).text.count("+")
    prepared = unicodedata.normalize("NFC", stored).replace(HELD, "").replace(GRAVE, "")
    read = 0
    for run in engine._RUN.finditer(engine._PLUS.sub("\0", prepared)):
        if "\0" in run.group():
            read += len(engine._read(run.group(), starts_sentence=False)[1])
    assert drawn_vowels == read
