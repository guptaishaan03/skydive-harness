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
    """Records calls; slams on the second chunk."""

    def type_text(self, text):
        self.calls.append(("type", text))
        if len(self.calls) == 2:
            raise FailSafeException("mouse in corner")


def test_corner_slam_translates_to_abort_error_not_raw_exception():
    ex = MacExecutor(driver=CornerSlamDriver(), abort_check=lambda: False)
    with pytest.raises(AbortError):
        ex.execute(Action("type", "a" * 100))
    # And it is NOT an ActionError — a refusal is the harness saying
    # no; an abort is the user saying stop. Distinct everywhere.
    assert not issubclass(AbortError, ActionError)


def test_corner_slam_mid_type_makes_no_further_driver_calls():
    d = CornerSlamDriver()
    ex = MacExecutor(driver=d, abort_check=lambda: False)
    with pytest.raises(AbortError):
        ex.execute(Action("type", "a" * 100))
    assert len(d.calls) == 2  # the slam chunk, and nothing after it


def test_refusal_takes_precedence_over_abort_for_irreversible_kinds():
    # With the abort set, a send still reports the harness's refusal,
    # not the user's abort — the two signals stay distinct (B4 review).
    d = FakeDriver()
    ex = MacExecutor(driver=d, abort_check=lambda: True)
    with pytest.raises(ActionError):
        ex.execute(Action("send", "x"))
    assert d.calls == []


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
