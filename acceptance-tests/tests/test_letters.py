"""The letter locator: "the "у" of "мука"" as bytes of the stored text, with the word rules of design D2."""

import importlib.util
import unicodedata
from pathlib import Path

import pytest

from support import letters
from support.letters import LocatorError, locate, locate_fragment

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


def test_a_typed_plus_is_a_character_of_the_text():
    stored = "м+ука"
    assert picked(stored, locate(stored, '"+"', "м+ука")) == "+"
    span = locate(stored, '"у"', "м+ука")
    assert (picked(stored, span), span.start) == ("у", len("м+".encode()))


@pytest.mark.parametrize("stored", ["му" + ACUTE + "ка", "м+у" + ACUTE + "ка"])
def test_an_accented_vowel_is_the_vowel_and_its_acute(stored):
    span = locate(stored, '"у' + ACUTE + '"', stored)
    assert picked(stored, span) == "у" + ACUTE


def test_the_vowel_alone_of_an_accented_vowel_stops_before_the_acute():
    stored = "му" + ACUTE + "ка"
    span = locate(stored, '"у"', stored)
    assert (span.start, span.end) == (2, 4)


def test_a_spacing_acute_is_named_with_its_vowel():
    stored = "співако´м"
    assert picked(stored, locate(stored, '"о´"', stored)) == "о´"


def test_a_word_of_a_longer_text_is_named_as_it_is_stored():
    stored = "Настоящая м+ука."
    assert picked(stored, locate_fragment(stored, "м+ука")) == "м+ука"
    assert picked(stored, locate(stored, '"Настоящая"', stored)) == "Настоящая"


@pytest.mark.parametrize("word", ["мука", "му" + ACUTE + "ка"])
def test_a_typed_plus_is_not_read_as_an_accent(word):
    with pytest.raises(LocatorError, match="in the text"):
        locate("м+ука", '"у"', word)


@pytest.mark.parametrize(("stored", "part"), [("м+ука", "ука"), ("м+ука", "м"), ("+он", "он")])
def test_a_plus_the_engine_takes_does_not_end_a_word(stored, part):
    with pytest.raises(LocatorError, match="no "):
        locate_fragment(stored, part)


@pytest.mark.parametrize(
    ("stored", "word", "before"),
    [("мо" + ACUTE + "л++око", "око", "мо" + ACUTE + "л++"), ("2+угол", "угол", "2+"), ("a+угол", "угол", "a+")],
)
def test_a_plus_the_engine_does_not_take_ends_a_word(stored, word, before):
    assert locate_fragment(stored, word).start == len(before.encode())


def test_a_fragment_of_several_letters():
    assert picked("мука", locate("мука", '"му"', "мука")) == "му"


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


def test_a_plus_is_no_part_of_the_vowel_after_it():
    stored = "а" + GRAVE + "втомо" + GRAVE + "т+огонщих"
    assert picked(stored, locate(stored, "fourth vowel", stored)) == "о"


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


def test_a_word_starting_with_a_digit_and_holding_a_plus():
    stored = "2уг+ол"
    assert picked(stored, locate(stored, '"о"', "2уг+ол")) == "о"
    assert picked("2+угол", locate("2+угол", '"у"', "2+угол")) == "у"


def test_a_one_letter_capital_word_can_be_located():
    assert picked("+О", locate("+О", '"О"', "+О")) == "О"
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
    assert picked(stored, locate_fragment(stored, "он+а")) == "он+а"
    assert picked(stored, locate(stored, '"а"', "он+а")) == "а"


@pytest.mark.parametrize(
    ("stored", "fragment", "before"),
    [
        ("он+а" + HELD + "X.", "он+а", ""),
        ("он+а" + HELD + HELD + KELVIN, "он+а", ""),
        ("X" + HELD + "она.", "она", "X" + HELD),
    ],
)
def test_a_held_character_does_not_join_a_word_to_a_letter_of_another_word(stored, fragment, before):
    span = locate_fragment(stored, fragment)
    start = len(before.encode())
    assert (span.start, span.end) == (start, start + len(fragment.encode()))


@pytest.mark.parametrize(
    ("stored", "part"),
    [
        ("он" + HELD + "+а.", "он"),
        ("он" + HELD + "+а.", "а"),
        ("он" + HELD + HELD + "+а.", "он" + HELD),
        ("он" + HELD + ACUTE + ".", "он"),
    ],
)
def test_a_held_character_inside_a_word_does_not_end_it(stored, part):
    with pytest.raises(LocatorError, match="no "):
        locate_fragment(stored, part)


def test_a_word_with_a_held_character_inside_it_is_one_context():
    stored = "Это он" + HELD + "+а."
    span = locate_fragment(stored, "он" + HELD + "+а")
    assert picked(stored, span) == "он" + HELD + "+а"


def test_a_word_inside_a_longer_one_of_other_letters_is_not_the_context():
    stored = "other the"
    span = locate(stored, '"e"', "the")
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


def test_the_plus_that_stays_in_its_word_is_the_one_the_engine_takes():
    spec = importlib.util.spec_from_file_location("omnivoice_stress", ENGINE_STRESS)
    engine = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(engine)
    assert letters._PLUS.pattern == engine._PLUS.pattern


DOT_BELOW = "\u0323"
SPLIT_BY_A_SIGN = "му" + DOT_BELOW + "ка"


def test_a_combining_sign_on_a_vowel_ends_the_word_after_it():
    span = locate(SPLIT_BY_A_SIGN, '"а"', "ка")
    assert (picked(SPLIT_BY_A_SIGN, span), span.start) == ("а", len(("му" + DOT_BELOW + "к").encode()))


def test_a_word_after_a_combining_sign_counts_toward_ambiguity():
    with pytest.raises(LocatorError, match="occurs 2 times"):
        locate(SPLIT_BY_A_SIGN + " ка", '"а"', "ка")


def test_a_sign_that_nfc_moves_past_a_breve_ends_the_word_after_both():
    stored = "му" + DOT_BELOW + BREVE + "ка"
    assert locate_fragment(stored, "ка").start == len(("му" + DOT_BELOW + BREVE).encode())


def test_a_mark_on_a_latin_letter_does_not_end_its_word():
    with pytest.raises(LocatorError, match="no "):
        locate_fragment("a" + DOT_BELOW + "\u0330b", "a" + DOT_BELOW)


DIAERESIS = "\u0308"


@pytest.mark.parametrize(
    ("stored", "fragment"),
    [
        # "ў" takes its breve across the dot below, so no word starts or ends between the two.
        ("му" + DOT_BELOW + BREVE + "ка", "му"),
        ("му" + DOT_BELOW + BREVE + "ка", "му" + DOT_BELOW),
        ("му" + DOT_BELOW + BREVE + "ка", DOT_BELOW + BREVE + "ка"),
        ("му" + DOT_BELOW + BREVE + "ка", BREVE + "ка"),
        # "ё" across two marks.
        ("е" + DOT_BELOW + "\u0330" + DIAERESIS + ".", "е" + DOT_BELOW),
        ("е" + DOT_BELOW + "\u0330" + DIAERESIS + ".", "\u0330" + DIAERESIS + "."),
        # NFC moves the dot below ahead of the acute, which the engine then reads with "ка".
        ("му" + ACUTE + DOT_BELOW + "ка", "му" + ACUTE),
        ("му" + ACUTE + DOT_BELOW + "ка", DOT_BELOW + "ка"),
        ("му" + ACUTE + DOT_BELOW + "ка", "ка"),
        # An acute after a marked Latin letter is still the engine's.
        ("a" + DOT_BELOW + ACUTE + "ка", "ка"),
    ],
)
def test_no_word_starts_or_ends_where_nfc_reads_across(stored, fragment):
    with pytest.raises(LocatorError, match="no "):
        locate_fragment(stored, fragment)


@pytest.mark.parametrize(
    ("stored", "fragment", "before"),
    [
        ("му" + DOT_BELOW + BREVE + "ка", "му" + DOT_BELOW + BREVE, ""),
        ("му" + DOT_BELOW + BREVE + "ка", "ка", "му" + DOT_BELOW + BREVE),
        ("му" + ACUTE + DOT_BELOW + "ка", "му", ""),
        ("му" + ACUTE + BREVE + "ка", "му" + ACUTE, ""),
        ("му" + ACUTE + BREVE + "ка", "ка", "му" + ACUTE + BREVE),
    ],
)
def test_a_word_starts_and_ends_where_the_engines_word_does(stored, fragment, before):
    span = locate_fragment(stored, fragment)
    start = len(before.encode())
    assert (span.start, span.end) == (start, start + len(fragment.encode()))


def test_the_first_vowel_is_not_taken_from_half_of_a_composed_letter():
    stored = "му" + DOT_BELOW + BREVE + "ка"
    with pytest.raises(LocatorError, match="no "):
        locate(stored, "first vowel", "му" + DOT_BELOW)
    assert picked(stored, locate(stored, "first vowel", stored)) == "а"
