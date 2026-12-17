import importlib.util
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from harness.loop import AgentLoop
from harness.perception import VirtualPerception
from harness.planner import RulePlanner
from harness.actions import VirtualExecutor
from harness.virtual_app import VirtualNotesApp

_spec = importlib.util.spec_from_file_location(
    "run_task1",
    Path(__file__).resolve().parent.parent / "tools" / "run_task1.py",
)
run_task1 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(run_task1)


def _virtual_loop():
    app = VirtualNotesApp()
    return AgentLoop(
        perception=VirtualPerception(app),
        executor=VirtualExecutor(app),
        planner=RulePlanner(),
    )


def test_script_prints_complete_transcript_and_exits_zero_on_pass(capsys):
    code = run_task1.main(["--text", "scripted"], loop_factory=_virtual_loop)
    assert code == 0
    events = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    assert events[0]["event"] == "task_start"
    assert events[-1]["event"] == "task_end" and events[-1]["passed"] is True
