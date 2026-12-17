import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from harness.actions import ActionError, MacExecutor
from harness.types import Action


class FakeWindow:
    """A stand-in control: a button occupying a rectangle. A click
    inside it flips its state — the executor-seam stand-in for the
    ticket's 'state change is verified' (real verification is the
    Loop reading a Frame back, C1/C2)."""

    def __init__(self):
        self.button = (100, 100, 160, 140)  # x1, y1, x2, y2
        self.pressed = False
        self.scroll_offset = 0

    def click(self, x, y):
        x1, y1, x2, y2 = self.button
        if x1 <= x <= x2 and y1 <= y <= y2:
            self.pressed = True

    def scroll(self, amount):
        self.scroll_offset += amount


class FakeDriver:
    def __init__(self, window=None):
        self.calls = []
        self.window = window

    def type_text(self, text):
        self.calls.append(("type", text))

    def press(self, key):
        self.calls.append(("key", key))

    def click(self, x, y):
        self.calls.append(("click", x, y))
        if self.window is not None:
            self.window.click(x, y)

    def scroll(self, amount):
        self.calls.append(("scroll", amount))
        if self.window is not None:
            self.window.scroll(amount)


def test_click_calls_driver_with_exact_coordinates():
    d = FakeDriver()
    MacExecutor(driver=d).execute(Action("click", "120,340"))
    assert d.calls == [("click", 120, 340)]


def test_click_on_target_control_changes_its_state():
    window = FakeWindow()
    MacExecutor(driver=FakeDriver(window)).execute(Action("click", "130,120"))
    assert window.pressed is True


def test_click_missing_target_leaves_state_unchanged():
    window = FakeWindow()
    MacExecutor(driver=FakeDriver(window)).execute(Action("click", "10,10"))
    assert window.pressed is False


def test_empty_click_arg_raises_and_driver_not_called():
    d = FakeDriver()
    with pytest.raises(ActionError):
        MacExecutor(driver=d).execute(Action("click", ""))
    assert d.calls == []


@pytest.mark.parametrize("bad", ["abc", "120", "1,2,3", "12.5,40", ",120", "120,"])
def test_malformed_click_arg_raises_and_driver_not_called(bad):
    d = FakeDriver()
    with pytest.raises(ActionError):
        MacExecutor(driver=d).execute(Action("click", bad))
    assert d.calls == []


@pytest.mark.parametrize("bad", ["-1,50", "50,-1"])
def test_negative_coordinates_raise_and_driver_not_called(bad):
    d = FakeDriver()
    with pytest.raises(ActionError):
        MacExecutor(driver=d).execute(Action("click", bad))
    assert d.calls == []


def test_scroll_calls_driver_with_exact_amount():
    d = FakeDriver()
    MacExecutor(driver=d).execute(Action("scroll", "-3"))
    assert d.calls == [("scroll", -3)]


def test_scroll_moves_window_offset():
    window = FakeWindow()
    MacExecutor(driver=FakeDriver(window)).execute(Action("scroll", "5"))
    assert window.scroll_offset == 5


@pytest.mark.parametrize("bad", ["", "0", "abc", "2.5"])
def test_bad_scroll_arg_raises_and_driver_not_called(bad):
    d = FakeDriver()
    with pytest.raises(ActionError):
        MacExecutor(driver=d).execute(Action("scroll", bad))
    assert d.calls == []
