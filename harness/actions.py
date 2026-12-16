from __future__ import annotations

from typing import Protocol

from .types import Action
from .virtual_app import VirtualNotesApp


class Executor(Protocol):
    def execute(self, action: Action) -> None: ...


class VirtualExecutor:
    def __init__(self, app: VirtualNotesApp):
        self.app = app

    def execute(self, action: Action) -> None:
        if action.kind == "open_app":
            self.app.open()
        elif action.kind == "type":
            self.app.type_text(action.arg)
        elif action.kind == "save":
            self.app.save()
        else:
            raise ValueError(f"virtual executor cannot do {action.kind!r}")


class DesktopExecutor:
    """Real desktop backend (pyautogui). Lazy import: constructing it on a
    headless machine is fine; executing without a display raises clearly.
    Coordinates come from a grounding model — never hard-coded here."""

    def __init__(self):
        self._pg = None

    def _gui(self):
        if self._pg is None:
            import pyautogui  # noqa: PLC0415

            pyautogui.FAILSAFE = True
            self._pg = pyautogui
        return self._pg

    def execute(self, action: Action) -> None:
        pg = self._gui()
        if action.kind == "type":
            pg.typewrite(action.arg, interval=0.01)
        elif action.kind == "key":
            pg.press(action.arg)
        elif action.kind == "click":
            x, y = (int(v) for v in action.arg.split(","))
            pg.click(x, y)
        elif action.kind == "scroll":
            pg.scroll(int(action.arg))
        else:
            raise ValueError(f"desktop executor: unsupported {action.kind!r}")
