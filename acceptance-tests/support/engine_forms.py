"""Asks the engine for the text its `normalize` gives each speech model (design D9)."""

import json
from pathlib import Path

from support.shared_case_runs import ROOT, offline, run_from_root

ENGINE_SOURCE = ROOT / "engine" / "src"
_SCRIPT = Path(__file__).with_name("prepare_in_engine.py")


def prepare_for_each_model(
    texts: list[str], language: str, engine_source: Path = ENGINE_SOURCE
) -> dict[str | None, list[str]]:
    """Each backend name of the engine, None included, with the form of each of the `texts`."""
    done = run_from_root(
        ["uv", "run", *offline(), "--group", "test", "python", str(_SCRIPT)],
        stdin=json.dumps({"language": language, "texts": texts}),
        variables={"PYTHONPATH": str(engine_source)},
    )
    assert done.returncode == 0, f"the engine could not prepare the texts:\n{done.stderr[-2000:].strip()}"
    prepared = dict(json.loads(done.stdout))
    assert any(prepared), "the engine names no speech model"
    return prepared


def unequal_forms(prepared: dict[str | None, list[str]]) -> list[str]:
    """The speech models without one non-empty text for both forms; empty when every model has one."""
    if not prepared:
        return ["no speech model's text was prepared"]
    return [
        f"backend {name!r} gets {plus!r} for the plus and {acute!r} for the acute"
        for name, (plus, acute) in prepared.items()
        if not plus or plus != acute
    ]
