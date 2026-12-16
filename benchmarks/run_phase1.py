"""Phase-1 benchmark: the dictate-and-save-note task, 5 runs.

Honest scope: this runs on the virtual desktop backend, so it proves the
loop (perceive/act/verify/retry/transcript/safety), not real-desktop
grounding. Real-desktop numbers come when the mss/pyautogui backends run
on a Mac. Method and results are written to benchmarks/results/phase1.json.
"""
from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from harness.actions import VirtualExecutor  # noqa: E402
from harness.loop import AgentLoop  # noqa: E402
from harness.perception import VirtualPerception  # noqa: E402
from harness.planner import NoteTask, RulePlanner  # noqa: E402
from harness.virtual_app import VirtualNotesApp  # noqa: E402

TEXT = "Accessibility is the use case, not the demo."
RUNS = 5


def one_run(flaky: bool = False):
    app = VirtualNotesApp(flaky_type_once=flaky)
    loop = AgentLoop(VirtualPerception(app), VirtualExecutor(app), RulePlanner())
    return loop.run(NoteTask(text=TEXT))


def main() -> int:
    results = [one_run() for _ in range(RUNS)]
    flaky = one_run(flaky=True)
    lat = [r.latency_ms for r in results]
    report = {
        "task": "dictate-and-save-note (virtual desktop backend)",
        "runs": RUNS,
        "passed": sum(r.passed for r in results),
        "latency_ms_mean": round(statistics.mean(lat), 2),
        "latency_ms_max": round(max(lat), 2),
        "flaky_run_passed_after_retry": flaky.passed,
        "flaky_run_type_attempts": [
            s.attempts for s in flaky.steps if s.step.action.kind == "type"
        ][0],
        "method": "5 fresh virtual-app runs; pass = every step verified in "
                  "the post-action frame; flaky run drops the first type "
                  "action to prove verify+retry catches it.",
    }
    out = Path(__file__).parent / "results" / "phase1.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    return 0 if report["passed"] == RUNS and flaky.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
