"""Scripted run of Benchmark Task 1 (dictate-and-save-note) on the
real backends — the script C2 runs on a Mac.

Prints the run's Transcript as JSON lines (and writes it to a file
with --out) and exits 0 when the task passes, 1 when it does not.
The loop factory is injectable so CI can exercise this entry point
with stubbed backends; the default factory builds MacPerception +
MacExecutor for a real Mac.

DISCLOSED LIMIT (C1 review): with the default real factory, this
script cannot pass yet. MacPerception frames carry text="" — the
vision/OCR description the Loop verifies against is F2's work — so
on a real Mac every step currently fails verify and the script
exits 1 with a complete Transcript of a failing run. That is the
honest state until F2 lands; C2's job is to run it and record
exactly that, not to expect a pass.

Usage: python tools/run_task1.py [--text "note text"] [--out FILE]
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
    parser.add_argument(
        "--out",
        default="transcript-task1.jsonl",
        help="transcript file (SCOPE: transcripts are local files by "
        "default — validation sweep); pass an empty string to skip",
    )
    args = parser.parse_args(argv)

    loop = (loop_factory or _real_loop)()
    result = loop.run(NoteTask(text=args.text))
    lines = [json.dumps(event) for event in result.transcript]
    for line in lines:
        print(line)
    if args.out:
        Path(args.out).write_text("\n".join(lines) + "\n")
    return 0 if result.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
