"""behave hooks for the acceptance suite."""

import os

from pages.speak import SpeakScreen
from support.app_driver import AppDriver
from support.driver_process import DriverError, DriverProcess, build_driver


def before_all(context):
    if not os.environ.get("OPENSPEC_ACCEPTANCE"):
        raise RuntimeError(
            "Run the suite via `python run_acceptance.py` (not plain `behave`).\n"
            "The wrapper extracts Gherkin from openspec/**/spec.md and composes the effective spec."
        )

    # A failure here would leave the HTML report empty, so a failed build fails each scenario instead.
    context.driver_build_error = None
    try:
        context.driver_executable = build_driver()
    except DriverError as e:
        context.driver_build_error = str(e)


def before_scenario(context, scenario):
    if context.driver_build_error:
        raise DriverError(context.driver_build_error)
    context.driver = DriverProcess(context.driver_executable)
    context.add_cleanup(context.driver.stop)
    context.driver.start()
    context.speak = SpeakScreen(AppDriver(context.driver))
