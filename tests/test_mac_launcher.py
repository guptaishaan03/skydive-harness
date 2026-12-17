import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from harness.actions import ActionError, MacLauncher


class FakeResult:
    def __init__(self, returncode=0, stderr=""):
        self.returncode = returncode
        self.stderr = stderr


class FakeRunner:
    def __init__(self, result):
        self.result = result
        self.calls = []

    def __call__(self, args, **kwargs):
        self.calls.append((args, kwargs))
        return self.result


def test_launcher_runs_open_dash_a_with_exact_name():
    runner = FakeRunner(FakeResult(0))
    MacLauncher(runner=runner, platform="darwin")("Notes")
    args, kwargs = runner.calls[0]
    assert args == ["open", "-a", "Notes"]
    assert kwargs.get("timeout") is not None


def test_launcher_nonzero_exit_raises_with_stderr():
    runner = FakeRunner(FakeResult(1, "Unable to find application named 'Nope'"))
    with pytest.raises(ActionError, match="Nope"):
        MacLauncher(runner=runner, platform="darwin")("Nope")


def test_launcher_refuses_on_non_mac_platform():
    runner = FakeRunner(FakeResult(0))
    with pytest.raises(ActionError):
        MacLauncher(runner=runner, platform="linux")("Notes")
    assert runner.calls == []


def test_launcher_timeout_surfaces_as_action_error_not_raw_exception():
    import subprocess

    def timing_out_runner(args, **kwargs):
        raise subprocess.TimeoutExpired(cmd=args, timeout=kwargs.get("timeout"))

    with pytest.raises(ActionError, match="timed out"):
        MacLauncher(runner=timing_out_runner, platform="darwin")("Notes")
