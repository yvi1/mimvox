import pytest

from support.driver_process import build_driver


@pytest.fixture(scope="session")
def driver_executable():
    return build_driver()
