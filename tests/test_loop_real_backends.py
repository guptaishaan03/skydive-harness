import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from harness.actions import AbortError, ActionError, MacExecutor
from harness.loop import AgentLoop
from harness.perception import MacPerception
from harness.planner import NoteTask, RulePlanner
from harness.types import Action

from tests._fakes import (
    FakeDriver,
    FakeLauncher,
    StubbedMacScreen,
    StubbedTextPerception,
)
from tests._images import make_png

TASK_TEXT = "hello real backends"


def stubbed_loop(texts):
    screen = StubbedMacScreen(texts)
    perception = StubbedTextPerception(
        MacPerception(grabber=screen.grabber), screen
    )
    driver = FakeDriver()
    launcher = FakeLauncher()
    executor = MacExecutor(driver=driver, launcher=launcher)
    loop = AgentLoop(
        perception=perception, executor=executor, planner=RulePlanner()
    )
    return loop, driver, launcher


def test_loop_runs_note_task_on_real_backends_against_stubbed_screen():
    texts = ["notes app open", TASK_TEXT, f"saved: {TASK_TEXT!r}"]
    loop, driver, launcher = stubbed_loop(texts)
    result = loop.run(NoteTask(text=TASK_TEXT))
    assert result.passed is True
    events = [e["event"] for e in result.transcript]
    assert events[0] == "task_start" and events[-1] == "task_end"
    assert events.count("step_attempt") == 3
    assert launcher.calls == ["notes"]  # open_app crossed the real executor
    assert ("hotkey", ("command", "s")) in driver.calls  # save = Cmd+S


def test_verify_still_bites_when_stubbed_text_never_matches():
    loop, _, _ = stubbed_loop(["irrelevant", "irrelevant", "irrelevant"])
    result = loop.run(NoteTask(text=TASK_TEXT))
    assert result.passed is False
    events = [e["event"] for e in result.transcript]
    assert events.count("step_attempt") == 3  # MAX_ATTEMPTS, then stop
    assert "step_failed" in events


def test_current_before_any_capture_returns_a_frame():
    perception = MacPerception(grabber=lambda: make_png((200, 200, 200)))
    frame = perception.current()
    assert frame is not None and frame.image is not None


def test_current_does_not_suppress_or_duplicate_the_next_change():
    images = iter([make_png((200, 200, 200)), make_png((200, 200, 200)), make_png((10, 10, 10))])
    perception = MacPerception(grabber=lambda: next(images))
    first = perception.current()
    assert perception.capture() is None  # same screen: no change
    changed = perception.capture()
    assert changed is not None and changed.digest != first.digest


def test_current_after_capture_returns_the_same_frame():
    images = iter([make_png((200, 200, 200)), make_png((10, 10, 10))])
    perception = MacPerception(grabber=lambda: next(images))
    perception.capture()  # baseline
    frame = perception.capture()
    assert perception.current() is frame


def test_save_action_drives_exactly_cmd_s():
    d = FakeDriver()
    MacExecutor(driver=d).execute(Action("save"))
    assert d.calls == [("hotkey", ("command", "s"))]


def test_save_with_abort_set_raises_abort_like_other_actions():
    d = FakeDriver()
    ex = MacExecutor(driver=d, abort_check=lambda: True)
    with pytest.raises(AbortError):
        ex.execute(Action("save"))
    assert d.calls == []
