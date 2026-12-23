import os
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

ACCEPTANCE = Path(__file__).resolve().parent.parent
# What the single command reads of this folder.
RUNNER = (
    "run_acceptance.py",
    "extract_gherkin.py",
    "openspec_effective_spec.py",
    "behave.ini",
    "environment.py",
    "pages",
    "steps",
    "support",
)


@pytest.fixture
def suite(tmp_path):
    """A copy of the suite and its specs, so that its runs write their reports inside `tmp_path`."""
    copy = tmp_path / "acceptance-tests"
    copy.mkdir()
    for name in RUNNER:
        source = ACCEPTANCE / name
        if source.is_dir():
            shutil.copytree(source, copy / name, ignore=shutil.ignore_patterns("__pycache__"))
        else:
            shutil.copy(source, copy)
    shutil.copytree(ACCEPTANCE.parent / "openspec", tmp_path / "openspec")
    return copy


def run_acceptance(suite, *args, env=None):
    return subprocess.run(
        [sys.executable, str(suite / "run_acceptance.py"), *args],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )


def read_report(folder):
    """The report as a tree, without the comments that hold its style and script."""
    text = (folder / "reports" / "behave-report.html").read_text(encoding="utf-8").removeprefix("<!DOCTYPE HTML>")
    return ET.fromstring(re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL))


def totals(report, what):
    """`{status: count}` of the "Features", "Scenarios" or "Steps" line, by `feature`, `scenario` or `step`."""
    line = report.find(f".//p[@id='{what}_totals']").text
    counts = line.partition(": ")[2]
    return {status: int(count) for status, count in (part.split(": ") for part in counts.split(", ") if part)}


def scenario_blocks(report):
    """Each scenario of the report by name: its heading's class and everything written under it."""
    blocks = {}
    for block in report.iterfind(".//div[@class='scenario']"):
        heading = block.find("h3")
        name = "".join(heading.itertext()).partition(": ")[2]
        blocks[name] = (heading.get("class"), "".join(block.itertext()))
    return blocks


def written(folder):
    return {path.name: path.stat().st_mtime_ns for path in folder.glob("*")}


def test_a_report_test_leaves_the_suites_own_reports_alone(suite):
    before = written(ACCEPTANCE / "reports")
    run_acceptance(suite, "--dry-run")
    assert written(ACCEPTANCE / "reports") == before


def test_the_single_command_writes_the_totals_of_the_scenarios_under_rules(suite):
    run_acceptance(suite, "--dry-run")
    report = read_report(suite)
    scenarios = list(report.iterfind(".//div[@class='scenario']"))
    assert scenarios
    assert sum(totals(report, "scenario").values()) == len(scenarios)
    assert sum(totals(report, "step").values()) >= len(scenarios)


def test_the_report_is_written_when_a_format_is_given_on_the_command_line(suite):
    run_acceptance(suite, "--dry-run", "-f", "plain")
    assert read_report(suite).find(".//p[@id='scenario_totals']") is not None


def test_the_report_of_a_failed_build_gives_the_reason_under_each_scenario(suite, tmp_path):
    done = run_acceptance(suite, env={"PATH": str(tmp_path)})
    assert "cargo is not on PATH" in done.stdout + done.stderr
    report = read_report(suite)
    scenarios = list(report.iterfind(".//div[@class='scenario']"))
    assert scenarios
    for scenario in scenarios:
        assert "cargo is not on PATH" in "".join(scenario.itertext())
    assert totals(report, "scenario") == {"hook_error": len(scenarios)}
    assert sum(totals(report, "step").values()) >= len(scenarios)


FEATURE = """\
Feature: Report

  Rule: First
    Scenario: passes
      Given a step that takes a while

    Scenario: fails
      Given a step that passes
      When a step that fails
      Then a step that passes

  Rule: Second
    Background:
      Given a step that passes

    Scenario: raises
      When a step that raises

    @broken_start
    Scenario: cannot start
      Then a step that passes

    @broken_end
    Scenario: cannot end
      Then a step that passes
"""

NEXT_FEATURE = """\
Feature: Next

  Scenario: comes after
    Given a step that passes
"""

STEPS = """\
import time

from behave import step


@step("a step that passes")
def passes(context):
    pass


@step("a step that takes a while")
def takes_a_while(context):
    time.sleep(0.2)


@step("a step that fails")
def fails(context):
    raise AssertionError("what was expected")


@step("a step that raises")
def raises(context):
    raise ValueError("what broke")
"""

HOOKS = """\
def before_scenario(context, scenario):
    if "broken_start" in scenario.tags:
        raise RuntimeError("why it cannot start")


def after_scenario(context, scenario):
    if "broken_end" in scenario.tags:
        raise RuntimeError("why it cannot end")
"""


def test_the_report_covers_rules_backgrounds_errors_and_hook_errors(tmp_path):
    (tmp_path / "features" / "steps").mkdir(parents=True)
    (tmp_path / "features" / "a.feature").write_text(FEATURE)
    (tmp_path / "features" / "b.feature").write_text(NEXT_FEATURE)
    (tmp_path / "features" / "steps" / "steps.py").write_text(STEPS)
    (tmp_path / "features" / "environment.py").write_text(HOOKS)
    # The suite's own formatter settings, so the report is the one a run of the suite writes.
    shutil.copy(ACCEPTANCE / "behave.ini", tmp_path / "behave.ini")
    subprocess.run(
        [sys.executable, "-m", "behave"],
        cwd=tmp_path,
        env={**os.environ, "PYTHONPATH": str(ACCEPTANCE)},
        capture_output=True,
        check=False,
    )
    report = read_report(tmp_path)

    assert totals(report, "feature") == {"failed": 1, "passed": 1}
    assert totals(report, "scenario") == {"passed": 2, "failed": 1, "error": 1, "hook_error": 2}
    assert totals(report, "step") == {"passed": 6, "failed": 1, "skipped": 1, "error": 1, "untested": 2}
    assert float(report.find(".//p[@id='duration']").text.split()[2]) >= 0.2

    blocks = scenario_blocks(report)
    for name, reason in [
        ("fails", "what was expected"),
        ("raises", "what broke"),
        ("cannot start", "why it cannot start"),
        ("cannot end", "why it cannot end"),
    ]:
        heading, written = blocks[name]
        assert (heading, reason in written) == ("failed", True), name
    assert blocks["passes"][0] is None
    assert blocks["comes after"][0] is None
