"""The letter locator: turns "the "у" of "мука"" into bytes of the stored text (design D2 and D8).

The text box shows the stored text as it is, so a spec names its letters: a typed `+` is a character of its own, and an
accented vowel is the vowel and then its acute. Where a word ends and what a vowel is follow the engine's preparation:
NFC, no U+E000, no graves. A starter followed by a starter that NFC would join (Hangul) is not joined.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from itertools import islice

ACUTE = "\u0301"
GRAVE = "\u0300"
HELD = "\ue000"
VOWELS = "аеєиіїоуюяыэёАЕЄИІЇОУЮЯЫЭЁ"
_CYR = "а-яёіїєґўА-ЯЁІЇЄҐЎ"
_APOS = "'’ʼ"
_PLUS = re.compile(r"(?:(?<=[" + _CYR + _APOS + r"])|(?<![\w+]))\+(?=[" + VOWELS + r"])")
_WORD_EXTRAS = frozenset(_APOS + ACUTE + "´ˊ")

_ORDINALS = {
    "first": 1,
    "second": 2,
    "third": 3,
    "fourth": 4,
    "fifth": 5,
    "sixth": 6,
    "seventh": 7,
    "eighth": 8,
    "ninth": 9,
    "tenth": 10,
    "last": -1,
}
_DESCRIPTOR = re.compile(rf'(?:(?P<ordinal>{"|".join(_ORDINALS)})\s+)?(?:(?P<vowel>vowel)|"(?P<text>.+)")', re.DOTALL)


class LocatorError(ValueError):
    """The spec names a letter the text does not show once."""


@dataclass(frozen=True)
class Span:
    """Bytes `start:end` of the stored text; a caret is `start == end`."""

    start: int
    end: int


def _clusters(stored: str) -> list[tuple[int, str]]:
    """Each starter with the combining marks after it, as `(start index, text)`: the units NFC works on."""
    clusters: list[tuple[int, str]] = []
    for i, c in enumerate(stored):
        if clusters and unicodedata.combining(c):
            start, text = clusters[-1]
            clusters[-1] = (start, text + c)
        else:
            clusters.append((i, c))
    return clusters


def _prepared(cluster: str) -> str:
    """What the engine reads of a cluster: its NFC, with no U+E000 and no grave left."""
    return "".join(c for c in unicodedata.normalize("NFC", cluster) if c not in (HELD, GRAVE))


def _kind(c: str, taken_plus: bool) -> str | None:
    """The kind of word a prepared character belongs to, or `None` for what is no word."""
    if taken_plus or c in _WORD_EXTRAS or re.match(r"[" + _CYR + r"]", c):
        return "engine"
    return "other" if c.isalnum() else None


def _word_kinds(text: str) -> list[tuple[str | None, ...]]:
    """For each character of `text`, the word kinds of the prepared characters it stands for.

    The engine's words are runs of Cyrillic letters and of each `+` that `_PLUS` takes, so a Latin letter or a digit
    beside one is another word's and ends it, and so does any other `+` or a combining mark that is no acute. What the
    preparation leaves nothing of stands for no kinds.
    """
    clusters = [cluster for _, cluster in _clusters(text)]
    pluses = {m.start() for m in _PLUS.finditer("".join(map(_prepared, clusters)))}
    kinds: list[tuple[str | None, ...]] = []
    at = 0
    for cluster in clusters:
        prepared = _prepared(cluster)
        read = [_kind(c, at + i in pluses) for i, c in enumerate(prepared)]
        if read[:1] == ["other"]:
            read = ["other"] * len(read)  # a mark on a Latin letter or a digit is part of its word
        # NFC moves and joins marks: kinds go out in the engine's order, the first one for each joined character too.
        taken = iter(read[:1] * (sum(len(_prepared(c)) for c in cluster) - len(read)) + read)
        kinds += [tuple(islice(taken, len(_prepared(c)))) for c in cluster]
        at += len(prepared)
    return kinds


def _inside_a_word(kinds: list[tuple[str | None, ...]], at: int) -> bool:
    """Whether one word goes on across position `at`, as the engine sees it with the removed characters gone."""
    before = next((read[-1] for read in reversed(kinds[:at]) if read), None)
    after = next((read[0] for read in kinds[at:] if read), None)
    return before is not None and before == after


def _occurrences(text: str, part: str) -> list[int]:
    found, at = [], text.find(part)
    while at != -1:
        found.append(at)
        at = text.find(part, at + 1)
    return found


def _context(stored: str, context: str) -> tuple[int, int]:
    """Where `context` stands in the text: whole words at its ends, once."""
    kinds = _word_kinds(stored)
    found = [
        at
        for at in _occurrences(stored, context)
        if not _inside_a_word(kinds, at) and not _inside_a_word(kinds, at + len(context))
    ]
    if not found:
        msg = f'no "{context}" in the text "{stored}"'
        raise LocatorError(msg)
    if len(found) > 1:
        msg = f'"{context}" occurs {len(found)} times in "{stored}"'
        raise LocatorError(msg)
    return found[0], found[0] + len(context)


def _pick(found: list[tuple[int, int]], ordinal: int | None, what: str, context: str) -> tuple[int, int]:
    if ordinal is None:
        if len(found) > 1:
            msg = f'{what} occurs {len(found)} times in "{context}"; say first, second or last'
            raise LocatorError(msg)
    elif not found or abs(ordinal) > len(found):
        msg = f'no {"last" if ordinal == -1 else ordinal} {what} in "{context}"'
        raise LocatorError(msg)
    if not found:
        msg = f'no {what} in "{context}"'
        raise LocatorError(msg)
    return found[0 if ordinal is None else ordinal - 1 if ordinal > 0 else ordinal]


def _vowels(context: str) -> list[tuple[int, int]]:
    """Each vowel the engine reads in the text, with the marks that follow it: an accented vowel counts as one."""
    found = []
    for start, cluster in _clusters(context):
        prepared = _prepared(cluster)
        if prepared and prepared[0] in VOWELS:
            end = start + len(cluster)
            while end < len(context) and (unicodedata.category(context[end]).startswith("M") or context[end] in "´ˊ"):
                end += 1
            found.append((start, end))
    return found


def _span(stored: str, start: int, end: int) -> Span:
    """The bytes of the characters `start:end` of the stored text."""
    return Span(len(stored[:start].encode()), len(stored[:end].encode()))


def locate(stored: str, letter: str, word: str) -> Span:
    """The bytes of `letter` in the text `word` of `stored`.

    `letter` is `"у"`, `first "е"`, `last "о"`, `fourth vowel` (an ordinal and `vowel`), or the bare text `у`. `word`
    is any piece of the text that starts and ends on whole words, such as `му́ка`, `пла̀щ‑пала́тка`, `2угол` or the whole
    text.
    """
    start, end = _context(stored, word)
    context = stored[start:end]
    described = _DESCRIPTOR.fullmatch(letter)
    ordinal = _ORDINALS[described["ordinal"]] if described and described["ordinal"] else None
    if described and described["vowel"]:
        found = _vowels(context)
        what = "vowel"
        if ordinal is None:
            msg = f'"{letter}" needs an ordinal such as first, fourth or last'
            raise LocatorError(msg)
    else:
        text = described["text"] if described else letter
        found = [(at, at + len(text)) for at in _occurrences(context, text)]
        what = f'"{text}"'
        if not found:
            msg = f'no {what} in "{context}"'
            raise LocatorError(msg)
    first, last = _pick(found, ordinal, what, context)
    return _span(stored, start + first, start + last)


def locate_fragment(stored: str, fragment: str) -> Span:
    """The bytes of a piece of the text that starts and ends on whole words, such as `му́ка`."""
    return _span(stored, *_context(stored, fragment))
