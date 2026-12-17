from __future__ import annotations

import time
from collections.abc import Callable

from .actions import AbortError, Executor
from .perception import VirtualPerception
from .planner import NoteTask, Planner
from .safety import SafetyGate
from .types import RunResult, StepResult

MAX_ATTEMPTS = 3


class AgentLoop:
    """Perceive -> act -> verify, every step, with a transcript.

    A step only counts as done when the post-action frame contains what
    the step expected. On mismatch it retries (bounded), then stops and
    reports — it never thrashes and never claims unverified success.
    """

    def __init__(
        self,
        perception: VirtualPerception,
        executor: Executor,
        planner: Planner,
        gate: SafetyGate | None = None,
        abort_check: Callable[[], bool] | None = None,
    ):
        self.perception = perception
        self.executor = executor
        self.planner = planner
        self.gate = gate or SafetyGate()
        # Injected abort signal (B4), same callable the executor
        # polls mid-type. None = no abort source; behaviour is then
        # exactly as before B4.
        self.abort_check = abort_check

    def _aborted(self) -> bool:
        return self.abort_check is not None and bool(self.abort_check())

    def run(self, task: NoteTask) -> RunResult:
        started = time.perf_counter()
        transcript: list[dict] = [
            {"event": "task_start", "task": task.name, "text": task.text}
        ]
        results: list[StepResult] = []
        passed_all = True
        aborted = False

        for step in self.planner.plan(task):
            if not self.gate.allowed(step.action):
                transcript.append(
                    {"event": "safety_block", "action": step.action.kind}
                )
                results.append(StepResult(step=step, attempts=0, passed=False))
                passed_all = False
                break

            before = self.perception.current()
            attempts, ok, after = 0, False, before
            while attempts < MAX_ATTEMPTS and not ok:
                if self._aborted():
                    aborted = True
                    break
                attempts += 1
                try:
                    self.executor.execute(step.action)
                except AbortError:
                    aborted = True
                    break
                frame = self.perception.capture() or self.perception.current()
                after = frame
                ok = step.expect in frame.text
                transcript.append(
                    {
                        "event": "step_attempt",
                        "action": step.action.kind,
                        "arg": step.action.arg,
                        "attempt": attempts,
                        "expect": step.expect,
                        "verified": ok,
                        "frame_digest": frame.digest,
                    }
                )
            results.append(
                StepResult(
                    step=step, attempts=attempts, passed=ok, aborted=aborted,
                    before=before.digest, after=after.digest,
                )
            )
            if aborted:
                # An abort is not a failure: no step_failed event, no
                # retry — the run ends here, marked aborted.
                passed_all = False
                transcript.append(
                    {
                        "event": "aborted",
                        "action": step.action.kind,
                        "arg": step.action.arg,
                    }
                )
                break
            if not ok:
                passed_all = False
                transcript.append(
                    {"event": "step_failed", "action": step.action.kind}
                )
                break

        latency_ms = (time.perf_counter() - started) * 1000
        transcript.append(
            {"event": "task_end", "passed": passed_all, "latency_ms": round(latency_ms, 2)}
        )
        return RunResult(
            task=task.name, passed=passed_all, aborted=aborted, steps=results,
            latency_ms=latency_ms, transcript=transcript,
        )
