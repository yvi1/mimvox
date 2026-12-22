import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from support.driver_process import ACCEPTANCE, DriverProcess

FAKE_ENGINE = ACCEPTANCE / "driver" / "fake_engine"


def requests_of(driver, method):
    answer = driver.request({"cmd": "engine_requests"})
    return [r["params"] for r in answer["requests"] if r["method"] == method]


@pytest.fixture
def engine(tmp_path):
    record = tmp_path / "record.jsonl"
    environment = {**os.environ, "PYTHONPATH": str(FAKE_ENGINE), "MIMVOX_FAKE_ENGINE_RECORD": str(record)}
    process = subprocess.Popen(
        [sys.executable, "-m", "mimvox_engine", "serve", "--runtime", "x", "--data-dir", str(tmp_path / "data")],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
        encoding="utf-8",
        env=environment,
    )
    (tmp_path / "data").mkdir()

    def ask(method, params=None, identifier="1"):
        process.stdin.write(json.dumps({"id": identifier, "method": method, "params": params or {}}) + "\n")
        process.stdin.flush()
        return json.loads(process.stdout.readline())

    ready = json.loads(process.stdout.readline())
    yield ready, ask, record
    process.stdin.close()
    process.wait(10)
    process.stdout.close()


def test_its_speech_model_lists_four_languages_and_reads_laugh(engine):
    ready, _, _ = engine
    assert ready["event"] == "ready"
    (model,) = ready["data"]["speech_models"]
    assert model["languages"] == ["ru", "uk", "be", "en"]
    assert model["marks"] == ["laugh"]


def test_it_records_every_request_with_its_text(engine):
    _, ask, record = engine
    for number, text in enumerate(["м+ука", "Привіт"], start=1):
        started = ask("tts.generate", {"text": text, "voice_id": "fake-voice"}, identifier=str(number))
        assert "job" in started["result"]
    asked = [json.loads(line) for line in Path(record).read_text(encoding="utf-8").splitlines()]
    assert [r["params"]["text"] for r in asked if r["method"] == "tts.generate"] == ["м+ука", "Привіт"]


def test_the_barrier_is_answered_and_left_out_of_the_record_by_the_driver(engine):
    _, ask, record = engine
    assert ask("driver.barrier") == {"id": "1", "result": {}}
    assert [json.loads(line)["method"] for line in Path(record).read_text(encoding="utf-8").splitlines()] == [
        "driver.barrier"
    ]


def test_the_app_asks_the_fake_engine_to_speak_each_text_it_generates(driver_executable):
    with DriverProcess(driver_executable) as driver:
        for text in ["м+ука", "Привіт."]:
            driver.request({"cmd": "set_text", "text": text})
            assert driver.request({"cmd": "generate"})["ok"] is True
        spoken = requests_of(driver, "tts.generate")
    assert [p["text"] for p in spoken] == ["м+ука", "Привіт."]
    assert {p["model"] for p in spoken} == {"omnivoice"}


def test_the_record_is_in_the_drivers_own_folder_and_not_in_its_data_folder(driver_executable):
    with DriverProcess(driver_executable) as driver:
        driver.request({"cmd": "set_text", "text": "а"})
        driver.request({"cmd": "generate"})
        assert (driver.data_dir.parent / "engine-requests.jsonl").is_file()
        assert not (driver.data_dir / "engine-requests.jsonl").exists()


def test_it_lists_the_components_of_a_full_install_with_exact_ukrainian_stress(engine):
    ready, _, _ = engine
    assert "ukrainian" in ready["data"]["components"]


def test_it_finds_no_language_in_any_text(engine):
    _, ask, _ = engine
    assert ask("text.language", {"text": "Привіт, світе"})["result"] == {"language": None}
