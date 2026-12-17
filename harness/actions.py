from __future__ import annotations

from typing import Protocol

from .types import IRREVERSIBLE, Action
from .virtual_app import VirtualNotesApp


class ActionError(RuntimeError):
    """An action the executor refuses or cannot perform. Raised before
    the driver is touched — an empty or refused action must never look
    like a silent success (honesty rule, cf. CaptureError)."""


class Driver(Protocol):
    """The low-level keyboard driver seam (pyautogui in production, a
    fake in tests — same injection pattern as MacPerception's grabber)."""

    def type_text(self, text: str) -> None: ...
    def press(self, key: str) -> None: ...


class PyAutoGuiDriver:
    """Real driver over pyautogui, lazy-imported so importing this
    module never needs a display.

    Known limit (named in B1, not discovered later): pyautogui's
    typewrite is effectively ASCII-only; non-ASCII text will not type
    correctly through it. A clipboard-paste fallback is a later
    ticket's decision.
    """

    def __init__(self):
        self._pg = None

    def _gui(self):
        if self._pg is None:
            import pyautogui  # noqa: PLC0415

            pyautogui.FAILSAFE = True
            self._pg = pyautogui
        return self._pg

    def type_text(self, text: str) -> None:
        self._gui().typewrite(text, interval=0.01)

    def press(self, key: str) -> None:
        self._gui().press(key)


class MacExecutor:
    """B1: type + key execution behind the Executor protocol.

    Scope is deliberately narrow: click/scroll are B2, open_app is
    B3, the failsafe is B4. Irreversible kinds (send/delete/pay/
    submit) are refused here as the last line — the Safety Gate in
    the Loop is upstream, but this executor cannot perform them.
    """

    def __init__(self, driver: Driver | None = None):
        self._driver = driver or PyAutoGuiDriver()

    def execute(self, action: Action) -> None:
        if action.kind in IRREVERSIBLE:
            raise ActionError(
                f"executor refuses irreversible action {action.kind!r}"
            )
        if action.kind == "type":
            if not action.arg:
                raise ActionError("type action with empty text")
            self._driver.type_text(action.arg)
        elif action.kind == "key":
            if not action.arg:
                raise ActionError("key action with empty key name")
            self._driver.press(action.arg)
        else:
            raise ActionError(
                f"MacExecutor does not support {action.kind!r} (B1 scope: type, key)"
            )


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
    """Pre-B1 scaffold, kept as-is and NOT claimed by any ticket yet:
    its click/scroll are B2's unstarted baseline, and type/key are
    superseded by MacExecutor above. Lazy import: constructing it on a
    headless machine is fine; executing without a display raises
    clearly. Coordinates come from a grounding model — never
    hard-coded here."""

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
