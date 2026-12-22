"""behave hooks for the acceptance suite."""

import os

from support.driver_process import DriverProcess, build_driver


def before_all(context):
    if not os.environ.get("OPENSPEC_ACCEPTANCE"):
        raise RuntimeError(
            "Run the suite via `python run_acceptance.py` (not plain `behave`).\n"
            "The wrapper extracts Gherkin from openspec/**/spec.md and composes the effective spec."
        )

    context.driver_executable = build_driver()


def before_scenario(context, scenario):
    context.driver = DriverProcess(context.driver_executable)
    context.add_cleanup(context.driver.stop)
    context.driver.start()
