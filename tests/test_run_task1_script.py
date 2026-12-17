import importlib.util
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tests._fakes import make_stubbed_loop

_spec = importlib.util.spec_from_file_location(
    "run_task1",
    Path(__file__).resolve().parent.parent / "tools" / "run_task1.py",
)
run_task1 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(run_task1)

TASK_TEXT = "scripted"


def _passing_loop():
    texts = ["notes app open", TASK_TEXT, f"saved: {TASK_TEXT!r}"]
    loop, _, _ = make_stubbed_loop(texts)
    return loop


def _failing_loop():
    loop, _, _ = make_stubbed_loop(["nope", "nope", "nope"])
    return loop


def test_script_prints_complete_transcript_and_exits_zero_on_pass(capsys, tmp_path):
    code = run_task1.main(["--text", TASK_TEXT, "--out", str(tmp_path / "t.jsonl")], loop_factory=_passing_loop)
    assert code == 0
    events = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    assert events[0]["event"] == "task_start"
    assert events[-1]["event"] == "task_end" and events[-1]["passed"] is True


def test_script_exits_nonzero_on_failure(capsys, tmp_path):
    code = run_task1.main(["--text", TASK_TEXT, "--out", str(tmp_path / "t.jsonl")], loop_factory=_failing_loop)
    assert code == 1
    events = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    assert events[-1]["event"] == "task_end" and events[-1]["passed"] is False
