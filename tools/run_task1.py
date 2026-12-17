"""Scripted run of Benchmark Task 1 (dictate-and-save-note) on the
real backends — the script C2 runs on a Mac.

Prints the run's Transcript as JSON lines and exits 0 when the task
passes, 1 when it does not. The loop factory is injectable so CI can
exercise this entry point with stubbed backends; the default factory
builds MacPerception + MacExecutor for a real Mac.

Usage: python tools/run_task1.py [--text "note text"]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from harness.loop import AgentLoop  # noqa: E402
from harness.planner import NoteTask, RulePlanner  # noqa: E402


def _real_loop() -> AgentLoop:
    from harness.actions import MacExecutor  # noqa: PLC0415
    from harness.perception import MacPerception  # noqa: PLC0415

    return AgentLoop(
        perception=MacPerception(),
        executor=MacExecutor(),
        planner=RulePlanner(),
    )


def main(argv=None, loop_factory=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--text", default="hello from skydive-harness")
    args = parser.parse_args(argv)

    loop = (loop_factory or _real_loop)()
    result = loop.run(NoteTask(text=args.text))
    for event in result.transcript:
        print(json.dumps(event))
    return 0 if result.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
