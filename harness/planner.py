from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from .types import Action, Step


@dataclass(frozen=True)
class NoteTask:
    text: str
    name: str = "dictate-and-save-note"


class Planner(Protocol):
    def plan(self, task: NoteTask) -> list[Step]: ...


class RulePlanner:
    """Phase-1 planner: deterministic steps for the note task.

    This is the swap point for a model planner (routed via llm-gateway):
    same input, same Step list out. The loop does not care which made it.
    """

    def plan(self, task: NoteTask) -> list[Step]:
        return [
            Step(Action("open_app", "notes"), expect="notes app open"),
            Step(Action("type", task.text), expect=task.text),
            Step(Action("save"), expect=f"saved: {task.text!r}"),
        ]
