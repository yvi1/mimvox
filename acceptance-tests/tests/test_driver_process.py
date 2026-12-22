import os
import signal
import tempfile
import time
from pathlib import Path

import pytest

from support.driver_process import DriverError, DriverProcess


def test_start_reports_the_ready_line_and_stop_removes_the_folder(driver_executable):
    driver = DriverProcess(driver_executable)
    driver.start()
    data_dir = driver.data_dir
    assert data_dir.is_dir()
    assert data_dir.parent.name.startswith("mimvox-driver-")
    driver.stop()
    assert not data_dir.parent.exists()


def test_a_command_gets_its_answer(driver_executable):
    with DriverProcess(driver_executable) as driver:
        assert driver.request({"cmd": "set_text", "text": "м+ука"}) == {"ok": True}
        answer = driver.request({"cmd": "observe"})
    assert answer["stored_text"] == "м+ука"
    assert answer["drawn_text"] == "м+ука"


def test_two_processes_use_different_folders(driver_executable):
    with DriverProcess(driver_executable) as first, DriverProcess(driver_executable) as second:
        assert first.data_dir != second.data_dir


def test_the_driver_never_uses_the_users_folder(driver_executable, monkeypatch):
    user_data = Path(tempfile.mkdtemp(prefix="user-data-"))
    monkeypatch.setenv("MIMVOX_DATA", str(user_data))
    with DriverProcess(driver_executable) as driver:
        driver.request({"cmd": "set_text", "text": "мука"})
        assert not driver.data_dir.is_relative_to(user_data)
    assert list(user_data.iterdir()) == []
    user_data.rmdir()


@pytest.mark.skipif(not hasattr(signal, "SIGKILL"), reason="no SIGKILL")
def test_stop_cleans_up_after_a_killed_driver(driver_executable):
    driver = DriverProcess(driver_executable)
    driver.start()
    root = driver.data_dir.parent
    os.kill(driver._process.pid, signal.SIGKILL)
    driver._process.wait()
    assert root.exists()
    driver.stop()
    assert not root.exists()
    # Its fake engine is ended with it, so it cannot make the folder again.
    time.sleep(1.0)
    assert not root.exists()


def test_stop_is_safe_twice_and_before_start(driver_executable):
    DriverProcess(driver_executable).stop()
    driver = DriverProcess(driver_executable)
    driver.start()
    driver.stop()
    driver.stop()


def test_a_request_after_stop_is_an_error(driver_executable):
    driver = DriverProcess(driver_executable)
    driver.start()
    driver.stop()
    with pytest.raises(DriverError, match="not running"):
        driver.request({"cmd": "set_text", "text": "a"})


def test_a_driver_that_cannot_start_names_why(tmp_path):
    script = tmp_path / "fails"
    script.write_text("#!/bin/sh\necho boom >&2\nexit 3\n")
    script.chmod(0o755)
    driver = DriverProcess(script)
    with pytest.raises(DriverError, match="ended before the ready line") as raised:
        driver.start()
    assert "boom" in str(raised.value)
    driver.stop()
