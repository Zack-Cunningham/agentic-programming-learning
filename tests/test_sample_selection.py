import io
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

from conftest import choose_sample_data
from test_validators import test_selected_sample_data as validate_selected_sample
from validator import SAMPLE_DATA, Finding, validate


class TerminalInput(io.StringIO):
    def isatty(self):
        return True


def test_failure_report_lists_each_rule_file_and_severity():
    findings = [
        Finding("RULE002", "high", "Model.xml", "Malformed XML"),
        Finding("RULE004", "medium", "assets.csv", "Missing CSV columns: type"),
        Finding("RULE012", "low", "lookup.csv", "Input file is missing"),
    ]
    with pytest.raises(pytest.fail.Exception) as failure:
        validate_selected_sample(("invalid", findings))
    assert str(failure.value) == (
        "invalid sample failed validation:\n"
        "RULE002 | high | Model.xml | Malformed XML\n"
        "RULE004 | medium | assets.csv | Missing CSV columns: type\n"
        "RULE012 | low | lookup.csv | Input file is missing"
    )
    assert failure.value.pytrace is False


def assert_sample_result(result, choice):
    findings = validate(SAMPLE_DATA / choice)
    if findings:
        assert result.returncode == 1, result.stdout + result.stderr
        assert "1 failed" in result.stdout
        for finding, count in Counter(findings).items():
            line = f"{finding.rule_id} | {finding.severity} | {finding.file} | {finding.message}"
            assert result.stdout.count(line) == count
        assert "def test_selected_sample_data" not in result.stdout
    else:
        assert result.returncode == 0, result.stdout + result.stderr
        assert "1 passed" in result.stdout
        assert "sample failed validation:" not in result.stdout


def test_interactive_selection_reprompts_on_invalid_choice(capsys):
    responses = iter(["other", " INVALID "])
    assert choose_sample_data(None, TerminalInput(), lambda _: next(responses)) == "invalid"
    assert "Please enter valid or invalid." in capsys.readouterr().out


def test_noninteractive_selection_defaults_to_valid():
    def unexpected_prompt(_):
        pytest.fail("A non-interactive run must not prompt")

    assert choose_sample_data(None, io.StringIO(), unexpected_prompt) == "valid"
    assert choose_sample_data("invalid", TerminalInput(), unexpected_prompt) == "invalid"


def test_unavailable_input_defaults_to_valid(capsys):
    def eof(_):
        raise EOFError

    assert choose_sample_data(None, TerminalInput(), eof) == "valid"
    assert "No input available; using valid sample data." in capsys.readouterr().out


@pytest.mark.parametrize("choice", ["valid", "invalid", None])
def test_pytest_uses_selected_sample(choice):
    command = [
        sys.executable,
        "-m",
        "pytest",
        "-q",
        f"{Path('tests') / 'test_validators.py'}::test_selected_sample_data",
    ]
    if choice is not None:
        command.append(f"--sample-data={choice}")
    result = subprocess.run(
        command,
        cwd=Path(__file__).resolve().parent.parent,
        input="",
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert_sample_result(result, choice or "valid")


def test_pytest_prompts_interactively():
    script = """
import builtins
import io
import sys
import pytest

class TerminalInput(io.StringIO):
    def isatty(self):
        return True

def prompt(message):
    print(message, end="")
    return "invalid"

sys.stdin = TerminalInput()
builtins.input = prompt
raise SystemExit(pytest.main(["-q", sys.argv[1]]))
"""
    target = f"{Path('tests') / 'test_validators.py'}::test_selected_sample_data"
    result = subprocess.run(
        [sys.executable, "-c", script, target],
        cwd=Path(__file__).resolve().parent.parent,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert_sample_result(result, "invalid")
    assert "Choose sample data (valid/invalid):" in result.stdout
