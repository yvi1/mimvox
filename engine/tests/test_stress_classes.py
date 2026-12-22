import json
import re
from pathlib import Path

# The app's Rust tests digest their own copy of these classes and compare it with the same value.
EXPECTED = json.loads(Path(__file__).with_name("stress_classes.json").read_text(encoding="utf-8"))["fnv1a"]
WORD = re.compile(r"\w")
LETTER = re.compile(r"[^\W\d_]")
SPACE = re.compile(r"\s")


def test_the_app_reads_the_same_character_classes():
    digest = 0xCBF29CE484222325  # 64-bit FNV-1a over one byte of flags per code point, surrogates left out
    for code in (*range(0xD800), *range(0xE000, 0x110000)):
        c = chr(code)
        flags = bool(WORD.match(c)) | bool(LETTER.match(c)) << 1 | bool(SPACE.match(c)) << 2
        digest = (digest ^ flags) * 0x100000001B3 % 2**64
    assert f"{digest:016x}" == EXPECTED
