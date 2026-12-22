"""The letter locator: turns "the "у" of "мука"" into bytes of the stored text (design D2 and D8).

A spec names letters as the user sees them, in the drawn text. `draw` rebuilds that text from the stored one and keeps,
for each drawn character, the stored characters behind it; `locate` finds the fragment in it and gives the stored bytes.
A drawn accent (`у́`) stands for its whole stored form: `+у`, `у́`, `+у́`, `+у̀`, `+у´`.

Which `+` the engine reads as a stress follows `take_marks` and `_read` after NFC, removing U+E000 and dropping graves.
Trim, pieces, phoneme groups and sentence starts cannot change that, so they are left out. A starter followed by a
starter that NFC would join (Hangul) is not joined. Where a word ends and what a vowel is follow the same preparation.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from itertools import accumulate

ACUTE = "\u0301"
GRAVE = "\u0300"
HELD = "\ue000"
VOWELS = "аеєиіїоуюяыэёАЕЄИІЇОУЮЯЫЭЁ"
_CYR = "а-яёіїєґўА-ЯЁІЇЄҐЎ"
_APOS = "'’ʼ"
_PLUS = re.compile(r"(?:(?<=[" + _CYR + _APOS + r"])|(?<![\w+]))\+(?=[" + VOWELS + r"])")
_SPACING_ACUTE = re.compile(r"(?<=[" + VOWELS + r"])[´ˊ]")
_RUN = re.compile(r"[" + _CYR + _APOS + r"\0\u0301]+")
_MARKS_AFTER_VOWEL = frozenset({ACUTE, "´", "ˊ", GRAVE})
_WORD_EXTRAS = frozenset(_APOS + ACUTE + "´ˊ")
_REMOVED = "removed"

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


@dataclass(frozen=True)
class Drawn:
    """The text as the text box draws it, and for each drawn character the stored characters `(start, end)`."""

    stored: str
    text: str
    spans: tuple[tuple[int, int], ...]

    def span(self, start: int, end: int) -> Span:
        """The stored bytes behind the drawn characters `start:end`."""
        first = min(s for s, _ in self.spans[start:end])
        last = max(e for _, e in self.spans[start:end])
        offsets = [0, *accumulate(len(c.encode()) for c in self.stored)]
        return Span(offsets[first], offsets[last])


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


def _absorbed(cluster: str) -> int:
    """How many characters of the cluster the first character of its NFC takes in."""
    first = unicodedata.normalize("NFC", cluster)[0]
    return next(m for m in range(1, len(cluster) + 1) if unicodedata.normalize("NFC", cluster[:m]) == first)


def _stressed_plus(prepared: str) -> set[int]:
    """The indexes of the `+` of `prepared` (NFC, no U+E000, no graves) from which the engine reads a stress."""
    plus = {m.start() for m in _PLUS.finditer(prepared)}
    marked = "".join("\0" if i in plus else c for i, c in enumerate(prepared))
    marked = _SPACING_ACUTE.sub(ACUTE, marked).replace("´", "'").replace("ˊ", "'")
    read: set[int] = set()
    for run in _RUN.finditer(marked):
        plain: list[str] = []
        stressed: set[int] = set()
        from_plus: dict[int, int] = {}
        for i, c in enumerate(run.group()):
            if c == "\0":
                stressed.add(len(plain))
                from_plus[len(plain)] = run.start() + i
            elif c == ACUTE:
                if plain and plain[-1] in VOWELS:
                    stressed.add(len(plain) - 1)
            else:
                plain.append(c)
        word = "".join(plain)
        if word.isupper() and sum(map(str.isalpha, word)) == 1:
            continue
        read |= {at for k, at in from_plus.items() if k in stressed}
    return read


def draw(stored: str, *, stress_language: bool = True) -> Drawn:
    """What the text box draws for `stored`: each `+` the engine reads as a stress becomes its vowel with an acute."""
    clusters = _clusters(stored)
    prepared = [
        (c, start) for start, text in clusters for c in unicodedata.normalize("NFC", text) if c not in (HELD, GRAVE)
    ]
    accents: dict[int, tuple[int, str]] = {}
    if stress_language:
        by_start = dict(clusters)
        for at in sorted(_stressed_plus("".join(c for c, _ in prepared))):
            vowel, vowel_start = prepared[at + 1]
            end = vowel_start + _absorbed(by_start[vowel_start])
            while end < len(stored) and stored[end] in _MARKS_AFTER_VOWEL:
                end += 1
            accents[prepared[at][1]] = (end, vowel)
    out, spans, i = [], [], 0
    while i < len(stored):
        if i in accents:
            end, vowel = accents[i]
            out += [vowel, ACUTE]
            spans += [(i, end)] * 2
            i = end
        else:
            out.append(stored[i])
            spans.append((i, i + 1))
            i += 1
    return Drawn(stored, "".join(out), tuple(spans))


def _prepared(cluster: str) -> str:
    """What the engine reads of a cluster: its NFC, with no U+E000 and no grave left."""
    return "".join(c for c in unicodedata.normalize("NFC", cluster) if c not in (HELD, GRAVE))


def _word_kinds(text: str) -> list[str | None]:
    """For each character of `text`, the kind of word it belongs to once prepared, or `None` for what is no word.

    The engine's words are runs of Cyrillic letters (`_RUN`), so a Latin letter or a digit beside one is another word's
    and ends it; a character of a combining mark is of its cluster's. What the preparation leaves nothing of is
    `_REMOVED`.
    """
    kinds: list[str | None] = []
    for _, cluster in _clusters(text):
        prepared = _prepared(cluster)
        first = prepared[:1]
        if not first:
            kind = _REMOVED
        elif first in _WORD_EXTRAS or re.match(r"[" + _CYR + r"]", first):
            kind = "engine"
        elif first.isalnum():
            kind = "other"
        else:
            kind = None
        kinds += [kind] * len(cluster)
    return kinds


def _inside_a_word(kinds: list[str | None], at: int) -> bool:
    """Whether one word goes on across position `at`, as the engine sees it with the removed characters gone."""
    before = next((kind for kind in reversed(kinds[:at]) if kind != _REMOVED), None)
    after = next((kind for kind in kinds[at:] if kind != _REMOVED), None)
    return before is not None and before == after


def _occurrences(text: str, part: str) -> list[int]:
    found, at = [], text.find(part)
    while at != -1:
        found.append(at)
        at = text.find(part, at + 1)
    return found


def _context(drawn: Drawn, context: str) -> tuple[int, int]:
    """Where `context` stands in the drawn text: whole words at its ends, once."""
    text = drawn.text
    kinds = _word_kinds(text)
    found = [
        at
        for at in _occurrences(text, context)
        if not _inside_a_word(kinds, at) and not _inside_a_word(kinds, at + len(context))
    ]
    if not found:
        msg = f'no "{context}" in the text, which the text box draws as "{text}"'
        raise LocatorError(msg)
    if len(found) > 1:
        msg = f'"{context}" occurs {len(found)} times in "{text}"'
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


def locate(stored: str, letter: str, word: str, *, stress_language: bool = True) -> Span:
    """The bytes of `letter` in the text `word` of what the text box draws for `stored`.

    `letter` is `"у"`, `first "е"`, `last "о"`, `fourth vowel` (an ordinal and `vowel`), or the bare text `у`. `word`
    is any piece of the drawn text that starts and ends on whole words, such as `му́ка`, `пла̀щ‑пала́тка`, `2угол`
    or the whole text.
    """
    drawn = draw(stored, stress_language=stress_language)
    start, end = _context(drawn, word)
    context = drawn.text[start:end]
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
    return drawn.span(start + first, start + last)


def locate_fragment(stored: str, fragment: str, *, stress_language: bool = True) -> Span:
    """The bytes of a piece of the drawn text that starts and ends on whole words, such as `му́ка`."""
    drawn = draw(stored, stress_language=stress_language)
    start, end = _context(drawn, fragment)
    return drawn.span(start, end)
