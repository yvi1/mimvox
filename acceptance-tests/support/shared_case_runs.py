"""Runs the engine's pytest and the app's Rust test over the shared stress cases and counts the cases each one checked.

The Rust test is found by its path and counted by the line it prints:
`shared stress cases checked: <count>`, after its last case and before it fails on any mismatch.
"""

import os
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ENGINE_TEST_FILE = "engine/tests/test_stress_cases.py"
# Each has one run per case.
ENGINE_CASE_TESTS = ("test_the_engine_reads_the_words_and_their_stressed_vowels", "test_holos_gets_the_text")
APP_TEST = "ui::stress::tests::shared_cases"
_APP_COUNT = re.compile(r"shared stress cases checked: (\d+)$", re.MULTILINE)


@dataclass
class CaseRun:
    checked: int
    passed: bool
    output: str


def run_engine_cases() -> CaseRun:
    with tempfile.TemporaryDirectory() as folder:
        report = Path(folder) / "report.xml"
        done = run_from_root(
            ["uv", "run", *offline(), "--group", "test", "pytest", ENGINE_TEST_FILE, f"--junitxml={report}"]
        )
        checked = engine_count(report.read_text(encoding="utf-8")) if report.is_file() else 0
    return CaseRun(checked, done.returncode == 0, _output(done))


def run_app_cases() -> CaseRun:
    command = ["cargo", "test", *offline(), "-p", "mimvox", "--bin", "mimvox"]
    done = run_from_root([*command, "--", "--exact", APP_TEST, "--nocapture"])
    return CaseRun(app_count(done.stdout), done.returncode == 0, _output(done))


def engine_count(junit_xml: str) -> int:
    """The cases that every per-case test of the engine ran, from pytest's JUnit report; a skipped run is not one."""
    ran = Counter(
        case.get("name", "").partition("[")[0]
        for case in ET.fromstring(junit_xml).iter("testcase")  # noqa: S314 - pytest's own report
        if case.find("skipped") is None
    )
    return min(ran[test] for test in ENGINE_CASE_TESTS)


def app_count(stdout: str) -> int:
    """The count the Rust test printed; 0 when it printed none, as when no test has its path."""
    counts = _APP_COUNT.findall(stdout)
    return int(counts[0]) if len(counts) == 1 else 0


def unchecked(runs: dict[str, CaseRun], total: int) -> list[str]:
    """What keeps each run from having checked all `total` cases; empty when they all did."""
    return [
        f"the {name} checked {run.checked} of {total} shared cases:\n{_tail(run)}"
        for name, run in runs.items()
        if run.checked != total
    ]


def disagreements(runs: dict[str, CaseRun], total: int) -> list[str]:
    """What keeps the runs from showing that all read all `total` cases as written; empty when they do.

    Each test compares what it reads with the case's words and stressed vowels, so passing runs agree with each other.
    """
    if not total:
        return ["there are no shared cases"]
    failed = [f"the {name}'s run failed:\n{_tail(run)}" for name, run in runs.items() if not run.passed]
    return unchecked(runs, total) + failed


def _tail(run: CaseRun) -> str:
    return run.output[-2000:].strip()


def _output(done: subprocess.CompletedProcess[str]) -> str:
    # A successful build's warnings would push the test's result out of the failure message.
    return done.stdout if done.returncode == 0 else done.stderr + done.stdout


def offline() -> list[str]:
    return ["--offline"] if os.environ.get("MIMVOX_DRIVER_OFFLINE") else []


def run_from_root(
    command: list[str], *, stdin: str | None = None, variables: dict[str, str] | None = None
) -> subprocess.CompletedProcess[str]:
    # uv would warn that the suite's own environment is not the engine's.
    environment = {name: value for name, value in os.environ.items() if name != "VIRTUAL_ENV"}
    return subprocess.run(
        command,
        cwd=ROOT,
        env=environment | (variables or {}),
        input=stdin,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
