"""crates/desktop/examples/fake_engine.py with a speech model for the Speak scenarios, and a record of every request."""

import importlib.util
import json
import os
import sys
from pathlib import Path
from types import ModuleType

ORIGINAL = Path(__file__).resolve().parents[4] / "crates" / "desktop" / "examples" / "fake_engine.py"
RECORD = os.environ.get("MIMVOX_FAKE_ENGINE_RECORD")
BARRIER = "driver.barrier"
LANGUAGES = ["ru", "uk", "be", "en"]
# What the full install lists, with the Ukrainian extension that exact stress needs.
COMPONENTS = ["speech", "omnivoice", "training", "translation", "native_accent", "music_removal", "ukrainian"]


def load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("fake_engine", ORIGINAL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main() -> int:
    fake = load()
    original_hello, original_handle = fake.hello, fake.handle

    def hello() -> dict:
        data = original_hello()
        model = data["speech_models"][0]
        model.update(languages=LANGUAGES, design_languages=LANGUAGES, marks=["laugh"])
        data["components"] = COMPONENTS
        return data

    def handle(data_dir: Path, req: dict) -> None:
        if RECORD:
            with Path(RECORD).open("a", encoding="utf-8") as record:
                record.write(json.dumps({"method": req.get("method"), "params": req.get("params") or {}}) + "\n")
        if req.get("method") == BARRIER:
            fake.send({"id": req.get("id"), "result": {}})
            return
        if req.get("method") == "text.language":
            # No language is found in the text, so the language of Speak is the one a scenario sets.
            fake.send({"id": req.get("id"), "result": {"language": None}})
            return
        original_handle(data_dir, req)

    fake.hello, fake.handle = hello, handle
    return fake.main()


if __name__ == "__main__":
    sys.exit(main())
