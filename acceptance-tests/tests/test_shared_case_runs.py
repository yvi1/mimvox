import pytest

from support.shared_case_runs import (
    ENGINE_CASE_TESTS,
    CaseRun,
    app_count,
    disagreements,
    engine_count,
    unchecked,
)

READS, HOLOS = ENGINE_CASE_TESTS


def report(*cases):
    return f"<testsuites><testsuite>{''.join(cases)}</testsuite></testsuites>"


def ran(name, result=""):
    return f'<testcase name="{name}">{result}</testcase>'


def test_a_case_counts_when_both_engine_tests_ran_it_whatever_the_result():
    xml = report(ran("test_there_are_shared_cases"), ran(f"{READS}[a]"), ran(f"{READS}[b]", "<failure/>"))
    assert engine_count(xml) == 0
    xml = xml.replace("</testsuite>", ran(f"{HOLOS}[a]") + ran(f"{HOLOS}[b]") + "</testsuite>")
    assert engine_count(xml) == 2


def test_a_skipped_engine_run_does_not_count():
    xml = report(ran(f"{READS}[a]"), ran(f"{READS}[b]", "<skipped/>"), ran(f"{HOLOS}[a]"), ran(f"{HOLOS}[b]"))
    assert engine_count(xml) == 1


@pytest.mark.parametrize(
    ("stdout", "count"),
    [
        ("running 1 test\ntest ui::stress::tests::shared_cases ... shared stress cases checked: 55\nok\n", 55),
        ("shared stress cases checked: 55\n", 55),
        ("\nrunning 0 tests\n\ntest result: ok. 0 passed; 0 failed; 552 filtered out\n", 0),
        ("running 1 test\ntest ui::stress::tests::shared_cases ... ok\n", 0),
    ],
)
def test_the_app_count_is_the_printed_one(stdout, count):
    assert app_count(stdout) == count


def test_runs_that_checked_every_case_pass_even_if_they_failed():
    assert unchecked({"engine": CaseRun(2, True, ""), "app": CaseRun(2, False, "")}, 2) == []


@pytest.mark.parametrize("checked", [0, 1, 3])
def test_a_run_with_another_count_is_named_with_its_output(checked):
    problems = unchecked({"engine": CaseRun(2, True, ""), "app": CaseRun(checked, True, "running 0 tests\n")}, 2)
    assert problems == [f"the app checked {checked} of 2 shared cases:\nrunning 0 tests"]


def test_runs_that_passed_on_every_case_agree():
    assert disagreements({"engine": CaseRun(2, True, ""), "app": CaseRun(2, True, "")}, 2) == []


@pytest.mark.parametrize("name", ["engine", "app"])
def test_a_failed_run_is_named_with_its_output_even_if_it_checked_every_case(name):
    runs = {"engine": CaseRun(2, True, ""), "app": CaseRun(2, True, "")}
    runs[name] = CaseRun(2, False, "assertion failed\n")
    assert disagreements(runs, 2) == [f"the {name}'s run failed:\nassertion failed"]


@pytest.mark.parametrize("checked", [0, 1, 3])
def test_a_passed_run_with_another_count_does_not_agree(checked):
    runs = {"engine": CaseRun(2, True, ""), "app": CaseRun(checked, True, "running 0 tests\n")}
    assert disagreements(runs, 2) == [f"the app checked {checked} of 2 shared cases:\nrunning 0 tests"]


def test_runs_over_no_cases_do_not_agree():
    runs = {"engine": CaseRun(0, True, ""), "app": CaseRun(0, True, "")}
    assert disagreements(runs, 0) == ["there are no shared cases"]
