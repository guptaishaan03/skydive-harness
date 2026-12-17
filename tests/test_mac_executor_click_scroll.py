import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from harness.actions import ActionError, MacExecutor
from harness.types import Action

from tests._fakes import FakeDriver, FakeWindow


def test_click_calls_driver_with_exact_coordinates():
    d = FakeDriver()
    MacExecutor(driver=d).execute(Action("click", "120,340"))
    assert d.calls == [("click", 120, 340)]


def test_click_inside_target_rect_flips_window_state_via_driver():
    window = FakeWindow()
    MacExecutor(driver=FakeDriver(window=window)).execute(Action("click", "130,120"))
    assert window.pressed is True


def test_click_missing_target_leaves_state_unchanged():
    window = FakeWindow()
    MacExecutor(driver=FakeDriver(window=window)).execute(Action("click", "10,10"))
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


def test_click_beyond_known_screen_size_raises_and_driver_not_called():
    d = FakeDriver()
    ex = MacExecutor(driver=d, screen_size=(1920, 1080))
    with pytest.raises(ActionError):
        ex.execute(Action("click", "99999,99999"))
    assert d.calls == []


def test_click_at_screen_edge_is_allowed_when_size_known():
    d = FakeDriver()
    ex = MacExecutor(driver=d, screen_size=(1920, 1080))
    ex.execute(Action("click", "1919,1079"))
    assert d.calls == [("click", 1919, 1079)]


def test_scroll_calls_driver_with_exact_amount():
    d = FakeDriver()
    MacExecutor(driver=d).execute(Action("scroll", "-3"))
    assert d.calls == [("scroll", -3)]


def test_scroll_moves_window_offset():
    window = FakeWindow()
    MacExecutor(driver=FakeDriver(window=window)).execute(Action("scroll", "5"))
    assert window.scroll_offset == 5


@pytest.mark.parametrize("bad", ["", "0", "abc", "2.5"])
def test_bad_scroll_arg_raises_and_driver_not_called(bad):
    d = FakeDriver()
    with pytest.raises(ActionError):
        MacExecutor(driver=d).execute(Action("scroll", bad))
    assert d.calls == []


def test_driver_supplied_screen_size_bounds_clicks_without_explicit_arg():
    # Validation sweep: the B2 bound was opt-in with no production
    # caller supplying it — the executor now asks the driver.
    d = FakeDriver(screen=(100, 100))
    ex = MacExecutor(driver=d)
    ex.execute(Action("click", "50,50"))
    with pytest.raises(ActionError):
        ex.execute(Action("click", "150,10"))
    assert d.calls == [("click", 50, 50)]
