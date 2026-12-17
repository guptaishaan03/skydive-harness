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


# Key names MacExecutor will press: the common pyautogui names a
# planner legitimately emits. Anything else is refused at the
# executor instead of mis-firing inside pyautogui at runtime
# (B1 review fix: the invalid-name failure mode was open while the
# empty-name one was closed). Single characters are also allowed.
VALID_KEYS = frozenset(
    {
        "enter", "return", "tab", "esc", "escape", "space", "backspace",
        "delete", "del", "up", "down", "left", "right", "home", "end",
        "pageup", "pagedown", "shift", "shiftleft", "shiftright",
        "ctrl", "ctrlleft", "ctrlright", "alt", "altleft", "altright",
        "command", "win", "insert", "capslock",
    }
    | {f"f{i}" for i in range(1, 13)}
)


def _load_pyautogui():
    import pyautogui  # noqa: PLC0415

    pyautogui.FAILSAFE = True
    return pyautogui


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
            self._pg = _load_pyautogui()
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
            if len(action.arg) > 1 and action.arg not in VALID_KEYS:
                raise ActionError(f"unknown key name {action.arg!r}")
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
