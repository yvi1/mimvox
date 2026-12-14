"""The optional listening experiment must stay testable without installing either voice."""

import importlib.util
import json
from pathlib import Path

import pytest

TOOL = Path(__file__).resolve().parents[2] / "tools" / "ru_tts"
spec = importlib.util.spec_from_file_location("ru_compare", TOOL / "compare.py")
compare = importlib.util.module_from_spec(spec)
spec.loader.exec_module(compare)


def test_each_voice_receives_its_own_stress_notation():
    expected = {"silero": "З+амок и зам+ок. +Уже.", "piper": "За́мок и замо́к. У́же."}
    assert compare.inputs(expected["silero"]) == compare.inputs(expected["piper"]) == expected


def test_default_pairs_use_the_same_words_and_include_both_stresses():
    rows = compare.cases(json.loads((TOOL / "phrases.json").read_text(encoding="utf-8")))
    assert {r["mode"] for r in rows} == {"auto", "manual"}
    assert {r["text"] for r in rows} >= {"Он произнёс слово «за́мок».", "Он произнёс слово «замо́к»."}
    assert all("+" not in r["inputs"]["piper"] and "\u0301" not in r["inputs"]["silero"] for r in rows)


@pytest.mark.parametrize("changed", ["З+амки.", "За+мок.", "Замок 3."])
def test_reject_mismatched_or_malformed_pairs(changed):
    with pytest.raises(ValueError, match=r"Russian words|changes more"):
        compare.cases([{"topic": "Проба", "text": "Замок.", "marked": changed}])


def test_damaged_weights_are_rejected_before_loading(tmp_path):
    (tmp_path / "silero.pt").write_bytes(b"interrupted download")
    with pytest.raises(ValueError, match="SHA-256"):
        compare.models(tmp_path, offline=True)


def test_player_embeds_audio_and_keeps_text_out_of_html(tmp_path):
    rows = compare.cases([{"topic": "</script>", "text": "Проба."}])
    (tmp_path / "sound.wav").write_bytes(b"RIFF")
    rows[0]["clips"] = {"silero": {"file": "sound.wav"}}
    compare.render(tmp_path, {"cases": rows})
    page = (tmp_path / "listen.html").read_text(encoding="utf-8")
    data = json.loads(page.split('type="application/json">', 1)[1].split("</script>", 1)[0])
    assert data["cases"][0]["topic"] == "</script>"
    assert data["cases"][0]["clips"]["silero"]["audio"] == "data:audio/wav;base64,UklGRg=="
