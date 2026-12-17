import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from harness.actions import AbortError, VirtualExecutor
from harness.loop import AgentLoop
from harness.perception import VirtualPerception
from harness.planner import NoteTask, RulePlanner
from harness.types import Action
from harness.virtual_app import VirtualNotesApp


def make_loop(abort_check=None, executor=None):
    app = VirtualNotesApp()
    loop = AgentLoop(
        perception=VirtualPerception(app),
        executor=executor or VirtualExecutor(app),
        planner=RulePlanner(),
        abort_check=abort_check,
    )
    return loop, app


def test_abort_during_task_stops_all_later_actions():
    # Abort flips on at the second poll: step 1 (open) runs, then the
    # run halts before the type step — no typing, no save, ever.
    state = {"polls": 0}

    def check():
        state["polls"] += 1
        return state["polls"] >= 2

    loop, app = make_loop(abort_check=check)
    result = loop.run(NoteTask(text="do not type this"))
    assert result.aborted is True
    assert result.passed is False
    assert app.buffer == "" and app.saved == ""


def test_transcript_marks_aborted_once_and_never_step_failed():
    state = {"polls": 0}

    def check():
        state["polls"] += 1
        return state["polls"] >= 2

    loop, _ = make_loop(abort_check=check)
    result = loop.run(NoteTask(text="x"))
    events = [e["event"] for e in result.transcript]
    assert events.count("aborted") == 1
    aborted = [e for e in result.transcript if e["event"] == "aborted"][0]
    assert aborted["action"] == "type"  # the step in progress
    assert "step_failed" not in events
    end = result.transcript[-1]
    assert end["event"] == "task_end" and end["passed"] is False


class AbortingExecutor(VirtualExecutor):
    def execute(self, action: Action) -> None:
        if action.kind == "type":
            raise AbortError("user stopped it")
        super().execute(action)


def test_abort_is_never_retried():
    app = VirtualNotesApp()
    loop = AgentLoop(
        perception=VirtualPerception(app),
        executor=AbortingExecutor(app),
        planner=RulePlanner(),
    )
    result = loop.run(NoteTask(text="hello"))
    assert result.aborted is True
    type_results = [r for r in result.steps if r.step.action.kind == "type"]
    assert type_results and type_results[0].attempts == 1


def test_no_abort_check_behaves_exactly_as_before():
    loop, app = make_loop()
    result = loop.run(NoteTask(text="normal"))
    assert result.passed is True and result.aborted is False
    assert app.saved == "normal"
