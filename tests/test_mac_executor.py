import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from harness.actions import ActionError, MacExecutor
from harness.types import Action


class FakeDriver:
    """Records calls; can also type into a fake text buffer (the test
    window stand-in) for the read-back acceptance test."""

    def __init__(self, buffer=None):
        self.calls = []
        self.buffer = buffer

    def type_text(self, text):
        self.calls.append(("type", text))
        if self.buffer is not None:
            self.buffer.append(text)

    def press(self, key):
        self.calls.append(("key", key))


def test_type_calls_driver_with_exact_text():
    d = FakeDriver()
    MacExecutor(driver=d).execute(Action("type", "Hello, harness! 123"))
    assert d.calls == [("type", "Hello, harness! 123")]


def test_key_calls_driver_with_exact_key():
    d = FakeDriver()
    MacExecutor(driver=d).execute(Action("key", "enter"))
    assert d.calls == [("key", "enter")]


def test_type_text_arrives_at_driver_buffer_in_full():
    # Seam test only (renamed per the B1 code-review: the earlier name
    # claimed a Perception read-back, which is C2's hardware check —
    # this proves the full string crosses the driver seam unmangled).
    buffer = []
    d = FakeDriver(buffer=buffer)
    MacExecutor(driver=d).execute(Action("type", "read me back"))
    assert "".join(buffer) == "read me back"


def test_invalid_key_name_raises_and_driver_not_called():
    d = FakeDriver()
    with pytest.raises(ActionError):
        MacExecutor(driver=d).execute(Action("key", "entr"))
    assert d.calls == []


def test_empty_type_raises_and_driver_not_called():
    d = FakeDriver()
    with pytest.raises(ActionError):
        MacExecutor(driver=d).execute(Action("type", ""))
    assert d.calls == []


def test_empty_key_raises_and_driver_not_called():
    d = FakeDriver()
    with pytest.raises(ActionError):
        MacExecutor(driver=d).execute(Action("key", ""))
    assert d.calls == []


@pytest.mark.parametrize("kind", ["send", "delete", "pay", "submit"])
def test_irreversible_kind_raises_and_driver_not_called(kind):
    d = FakeDriver()
    with pytest.raises(ActionError):
        MacExecutor(driver=d).execute(Action(kind, "x"))
    assert d.calls == []


def test_actions_execute_in_order():
    d = FakeDriver()
    ex = MacExecutor(driver=d)
    ex.execute(Action("type", "a"))
    ex.execute(Action("key", "tab"))
    ex.execute(Action("type", "b"))
    assert d.calls == [("type", "a"), ("key", "tab"), ("type", "b")]


def test_unsupported_kind_raises():
    d = FakeDriver()
    with pytest.raises(ActionError):
        MacExecutor(driver=d).execute(Action("open_app", "notes"))
    assert d.calls == []
