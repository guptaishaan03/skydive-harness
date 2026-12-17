import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from harness.actions import ActionError, MacExecutor
from harness.types import Action

from tests._fakes import FakeDriver, FakeLauncher


def test_open_app_calls_launcher_with_exact_name():
    launcher = FakeLauncher()
    MacExecutor(driver=FakeDriver(), launcher=launcher).execute(
        Action("open_app", "Notes")
    )
    assert launcher.calls == ["Notes"]


def test_open_app_records_frontmost_in_fake_launcher():
    # Seam bookkeeping only (renamed per the B3 code-review: the fake
    # sets frontmost itself, so this proves the name crossed the seam
    # unstripped/unmangled — 'comes to front' and 'Frame shows it'
    # are C1/C2's real checks, not this test's).
    launcher = FakeLauncher()
    MacExecutor(driver=FakeDriver(), launcher=launcher).execute(
        Action("open_app", "Notes")
    )
    assert launcher.frontmost == "Notes"


def test_whitespace_only_name_raises_and_launcher_not_called():
    launcher = FakeLauncher()
    with pytest.raises(ActionError):
        MacExecutor(driver=FakeDriver(), launcher=launcher).execute(
            Action("open_app", "   ")
        )
    assert launcher.calls == []


def test_padded_name_is_stripped_before_launch():
    launcher = FakeLauncher()
    MacExecutor(driver=FakeDriver(), launcher=launcher).execute(
        Action("open_app", "  Notes  ")
    )
    assert launcher.calls == ["Notes"]


def test_empty_app_name_raises_and_launcher_not_called():
    launcher = FakeLauncher()
    with pytest.raises(ActionError):
        MacExecutor(driver=FakeDriver(), launcher=launcher).execute(
            Action("open_app", "")
        )
    assert launcher.calls == []


@pytest.mark.parametrize("bad", ["../Notes", "Apps/Notes", "-a", "--hide", "Notes\x00"])
def test_unsafe_app_name_raises_and_launcher_not_called(bad):
    launcher = FakeLauncher()
    with pytest.raises(ActionError):
        MacExecutor(driver=FakeDriver(), launcher=launcher).execute(
            Action("open_app", bad)
        )
    assert launcher.calls == []


def test_launcher_failure_surfaces_as_action_error():
    launcher = FakeLauncher(fail=True)
    with pytest.raises(ActionError):
        MacExecutor(driver=FakeDriver(), launcher=launcher).execute(
            Action("open_app", "NoSuchApp")
        )
