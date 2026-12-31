import sys
from collections.abc import Callable
from typing import TextIO

import pytest

from validator import SAMPLE_DATA, validate


_CHOICE = pytest.StashKey[str]()
_CHOICES = ("valid", "invalid")


def choose_sample_data(option: str | None, stdin: TextIO, prompt: Callable[[str], str]) -> str:
    if option is not None:
        return option
    if not stdin.isatty():
        return "valid"
    while True:
        try:
            choice = prompt("Choose sample data (valid/invalid): ").strip().lower()
        except EOFError:
            print("\nNo input available; using valid sample data.")
            return "valid"
        if choice in _CHOICES:
            return choice
        print("Please enter valid or invalid.")


def pytest_addoption(parser):
    parser.addoption(
        "--sample-data",
        choices=_CHOICES,
        default=None,
        help="Choose sample data without prompting: valid or invalid.",
    )


def pytest_sessionstart(session):
    config = session.config
    capture = config.pluginmanager.getplugin("capturemanager")
    if capture is not None:
        capture.suspend_global_capture(in_=True)
    try:
        config.stash[_CHOICE] = choose_sample_data(
            config.getoption("--sample-data"), sys.stdin, input
        )
    finally:
        if capture is not None:
            capture.resume_global_capture()


@pytest.fixture(scope="session")
def selected_sample(request):
    choice = request.config.stash[_CHOICE]
    findings = validate(SAMPLE_DATA / choice)
    return choice, findings
