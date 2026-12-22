import shutil
import subprocess
import sys
from pathlib import Path

ACCEPTANCE = Path(__file__).resolve().parent.parent
REPORT = ACCEPTANCE / "reports" / "behave-report.html"


def run_acceptance(*args, env=None):
    shutil.rmtree(REPORT.parent, ignore_errors=True)
    return subprocess.run(
        [sys.executable, str(ACCEPTANCE / "run_acceptance.py"), *args],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )


def assert_report():
    assert REPORT.is_file()
    assert "<html" in REPORT.read_text(encoding="utf-8")


def test_the_single_command_writes_the_html_report():
    run_acceptance("--dry-run")
    assert_report()


def test_the_report_is_written_when_a_format_is_given_on_the_command_line():
    run_acceptance("--dry-run", "-f", "plain")
    assert_report()


def test_the_report_is_written_when_the_driver_cannot_be_built(tmp_path):
    done = run_acceptance(env={"PATH": str(tmp_path)})
    assert "cargo is not on PATH" in done.stdout + done.stderr
    assert_report()
