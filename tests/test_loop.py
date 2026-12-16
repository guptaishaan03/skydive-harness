import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from harness.actions import VirtualExecutor
from harness.loop import AgentLoop
from harness.perception import VirtualPerception
from harness.planner import NoteTask, RulePlanner
from harness.safety import SafetyGate
from harness.types import Action
from harness.virtual_app import VirtualNotesApp

TEXT = "hello harness"


def make(flaky=False):
    app = VirtualNotesApp(flaky_type_once=flaky)
    perc = VirtualPerception(app)
    loop = AgentLoop(perc, VirtualExecutor(app), RulePlanner())
    return app, perc, loop


def test_task_passes_end_to_end():
    app, _, loop = make()
    r = loop.run(NoteTask(text=TEXT))
    assert r.passed and app.saved == TEXT
    assert all(s.passed for s in r.steps)


def test_verify_catches_dropped_action_and_retries():
    _, _, loop = make(flaky=True)
    r = loop.run(NoteTask(text=TEXT))
    assert r.passed
    type_step = [s for s in r.steps if s.step.action.kind == "type"][0]
    assert type_step.attempts == 2


def test_perception_is_change_triggered():
    app, perc, _ = make()
    assert perc.capture() is not None
    assert perc.capture() is None  # no change -> no new frame
    app.open()
    assert perc.capture() is not None
    assert perc.skips == 1


def test_safety_gate_blocks_send_by_default():
    gate = SafetyGate()
    assert gate.allowed(Action("type", "x")) is True
    assert gate.allowed(Action("send")) is False
    assert gate.asked[0].kind == "send"


def test_safety_gate_allows_send_with_approval():
    gate = SafetyGate(approver=lambda a: True)
    assert gate.allowed(Action("send")) is True


def test_transcript_records_every_attempt():
    _, _, loop = make()
    r = loop.run(NoteTask(text=TEXT))
    events = [t["event"] for t in r.transcript]
    assert events[0] == "task_start" and events[-1] == "task_end"
    assert events.count("step_attempt") == 3
