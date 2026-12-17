import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from harness.actions import AbortError, ActionError, MacExecutor
from harness.types import Action

from tests._fakes import FakeDriver, FakeLauncher


class FailSafeException(Exception):
    """Stands in for pyautogui's corner-slam exception (same class
    name — the executor translates by that contract)."""


class CornerSlamDriver(FakeDriver):
    def type_text(self, text):
        raise FailSafeException("mouse in corner")


def test_corner_slam_translates_to_abort_error_not_raw_exception():
    ex = MacExecutor(driver=CornerSlamDriver())
    with pytest.raises(AbortError):
        ex.execute(Action("type", "hello"))
    # And it is NOT an ActionError — a refusal is the harness saying
    # no; an abort is the user saying stop. Distinct everywhere.
    assert not issubclass(AbortError, ActionError)


def test_abort_already_set_raises_before_driver_is_called():
    d = FakeDriver()
    ex = MacExecutor(driver=d, abort_check=lambda: True)
    with pytest.raises(AbortError):
        ex.execute(Action("type", "hello"))
    assert d.calls == []


def test_long_type_stops_mid_type_on_abort_with_strict_prefix_typed():
    d = FakeDriver()
    state = {"checks": 0}

    def flip_after_two():
        state["checks"] += 1
        return state["checks"] > 2

    ex = MacExecutor(driver=d, abort_check=flip_after_two)
    with pytest.raises(AbortError):
        ex.execute(Action("type", "a" * 100))
    typed = "".join(arg for kind, arg in d.calls if kind == "type")
    assert 0 < len(typed) < 100
    assert ("a" * 100).startswith(typed)


def test_long_type_without_abort_types_full_text_in_order():
    d = FakeDriver()
    ex = MacExecutor(driver=d, abort_check=lambda: False)
    text = "x" * 70 + "yz"
    ex.execute(Action("type", text))
    typed = "".join(arg for kind, arg in d.calls if kind == "type")
    assert typed == text


@pytest.mark.parametrize(
    "action",
    [Action("click", "10,10"), Action("key", "enter"), Action("open_app", "Notes")],
)
def test_abort_applies_to_all_action_kinds(action):
    d = FakeDriver()
    launcher = FakeLauncher()
    ex = MacExecutor(driver=d, launcher=launcher, abort_check=lambda: True)
    with pytest.raises(AbortError):
        ex.execute(action)
    assert d.calls == [] and launcher.calls == []
