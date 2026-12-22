"""Run by `engine_forms.py` with the engine's Python, not the suite's: texts in on stdin, their forms out on stdout."""

import json
import sys

from mimvox_engine import backends
from mimvox_engine.backends import omnivoice_text


def main() -> None:
    request = json.load(sys.stdin)
    # None is what the OmniVoice worker and voice design pass.
    names = [None, *(backend.name for backend in backends.all_backends())]
    prepared = [
        [name, [omnivoice_text.normalize(text, request["language"], backend=name) for text in request["texts"]]]
        for name in names
    ]
    json.dump(prepared, sys.stdout)


if __name__ == "__main__":
    main()
