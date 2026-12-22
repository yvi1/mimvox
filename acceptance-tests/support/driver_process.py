"""The headless app driver (acceptance-tests/driver) as a child process: built once, one process per scenario."""

import contextlib
import json
import os
import queue
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
from pathlib import Path
from typing import Self

ACCEPTANCE = Path(__file__).resolve().parent.parent
MANIFEST = ACCEPTANCE / "driver" / "Cargo.toml"
BINARY_NAME = "mimvox-acceptance-driver"
START_TIMEOUT = 120.0
REPLY_TIMEOUT = 30.0
STOP_TIMEOUT = 10.0
FOLDER_PREFIX = "mimvox-driver-"


class DriverError(Exception):
    pass


def build_driver() -> Path:
    """Builds the driver and returns its executable; set MIMVOX_DRIVER_OFFLINE=1 to build with `--offline`."""
    command = ["cargo", "build", "--manifest-path", str(MANIFEST), "--message-format=json-render-diagnostics"]
    if os.environ.get("MIMVOX_DRIVER_OFFLINE"):
        command.append("--offline")
    try:
        done = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", check=False)
    except FileNotFoundError as e:
        msg = "cannot build the driver: cargo is not on PATH"
        raise DriverError(msg) from e
    if done.returncode != 0:
        msg = f"cargo build of the driver failed (exit {done.returncode}):\n{done.stderr[-4000:]}"
        raise DriverError(msg)
    for line in done.stdout.splitlines():
        try:
            message = json.loads(line)
        except json.JSONDecodeError:
            continue
        is_driver = message.get("reason") == "compiler-artifact" and message["target"]["name"] == BINARY_NAME
        if is_driver and message.get("executable"):
            return Path(message["executable"])
    msg = f"cargo built the driver but named no executable for {BINARY_NAME}"
    raise DriverError(msg)


class DriverProcess:
    """One driver process: one JSON object per line on stdin and stdout. `stop` is safe to call at any time."""

    def __init__(self, executable: Path) -> None:
        self.executable = Path(executable)
        self.data_dir: Path | None = None
        self._process: subprocess.Popen[str] | None = None
        self._stderr: Path | None = None
        self._pump_thread: threading.Thread | None = None
        self._lines: queue.Queue[str | None] = queue.Queue()

    def start(self) -> None:
        handle, name = tempfile.mkstemp(prefix="mimvox-driver-stderr-")
        os.close(handle)
        self._stderr = Path(name)
        # The Python that runs the driver's fake engine is the one that runs the suite.
        environment = {**os.environ}
        environment.setdefault("MIMVOX_DRIVER_PYTHON", sys.executable)
        with self._stderr.open("ab") as stderr:
            self._process = subprocess.Popen(
                [str(self.executable)],
                env=environment,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=stderr,
                text=True,
                encoding="utf-8",
                # A group of its own, so `stop` also ends the fake engine of a driver that was killed.
                start_new_session=hasattr(os, "killpg"),
            )
        self._pump_thread = threading.Thread(target=self._pump, args=(self._process,), daemon=True)
        self._pump_thread.start()
        ready = self._read(START_TIMEOUT, "the ready line")
        if ready.get("ready") is not True or not ready.get("data_dir"):
            msg = f"the driver's first line is not the ready line: {ready}{self._stderr_tail()}"
            raise DriverError(msg)
        self.data_dir = Path(ready["data_dir"])

    def request(self, command: dict) -> dict:
        """Sends one command and returns its one answer."""
        process = self._running()
        try:
            process.stdin.write(json.dumps(command) + "\n")
            process.stdin.flush()
        except OSError as e:
            msg = f"cannot write to the driver: {e}{self._stderr_tail()}"
            raise DriverError(msg) from e
        return self._read(REPLY_TIMEOUT, f"the answer to {command.get('cmd')!r}")

    def stop(self) -> None:
        """Asks the driver to quit, then ends it if it does not, and removes its temporary folder if it left one."""
        process, self._process = self._process, None
        try:
            if process is not None:
                self._end(process)
        finally:
            self._remove_folder()
            if self._stderr is not None:
                self._stderr.unlink(missing_ok=True)

    def __enter__(self) -> Self:
        self.start()
        return self

    def __exit__(self, *_exc: object) -> None:
        self.stop()

    def _end(self, process: subprocess.Popen[str]) -> None:
        if process.poll() is None:
            try:
                process.stdin.write('{"cmd":"quit"}\n')
                process.stdin.close()
            except OSError:
                pass
            try:
                process.wait(STOP_TIMEOUT)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
        if hasattr(os, "killpg"):
            with contextlib.suppress(OSError):
                os.killpg(process.pid, signal.SIGKILL)
        if self._pump_thread is not None:
            self._pump_thread.join(STOP_TIMEOUT)
        process.stdout.close()

    def _remove_folder(self) -> None:
        # A killed driver cannot clean up after itself; only a folder of its own kind and place is removed.
        if self.data_dir is None:
            return
        root = self.data_dir.parent
        if root.name.startswith(FOLDER_PREFIX) and root.parent == Path(tempfile.gettempdir()).resolve():
            shutil.rmtree(root, ignore_errors=True)

    def _running(self) -> subprocess.Popen[str]:
        if self._process is None or self._process.poll() is not None:
            msg = f"the driver is not running{self._stderr_tail()}"
            raise DriverError(msg)
        return self._process

    def _pump(self, process: subprocess.Popen[str]) -> None:
        for line in process.stdout:
            self._lines.put(line)
        self._lines.put(None)

    def _read(self, timeout: float, what: str) -> dict:
        try:
            line = self._lines.get(timeout=timeout)
        except queue.Empty:
            msg = f"no {what} from the driver in {timeout:g} s{self._stderr_tail()}"
            raise DriverError(msg) from None
        if line is None:
            msg = f"the driver ended before {what}{self._stderr_tail()}"
            raise DriverError(msg)
        try:
            return json.loads(line)
        except json.JSONDecodeError as e:
            msg = f"{what} is not JSON: {line!r}"
            raise DriverError(msg) from e

    def _stderr_tail(self) -> str:
        text = ""
        if self._stderr is not None and self._stderr.exists():
            text = self._stderr.read_text(encoding="utf-8", errors="replace").strip()
        return f"\ndriver stderr:\n{text[-2000:]}" if text else ""
