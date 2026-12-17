from __future__ import annotations

from collections.abc import Callable
from typing import Protocol

from .types import IRREVERSIBLE, Action
from .virtual_app import VirtualNotesApp


class ActionError(RuntimeError):
    """An action the executor refuses or cannot perform. Raised before
    the driver is touched — an empty or refused action must never look
    like a silent success (honesty rule, cf. CaptureError)."""


class AbortError(RuntimeError):
    """The user stopped the run (failsafe corner-slam or the injected
    abort check). Deliberately NOT an ActionError: a refusal is the
    harness saying no; an abort is the user saying stop. The Loop
    never retries an abort and never reports it as a step failure."""


# Long text is typed in chunks of this size when an abort check is
# installed, so an abort can stop a type mid-way (B4 acceptance).
TYPE_CHUNK_SIZE = 32


class Driver(Protocol):
    """The low-level keyboard driver seam (pyautogui in production, a
    fake in tests — same injection pattern as MacPerception's grabber)."""

    def type_text(self, text: str) -> None: ...
    def press(self, key: str) -> None: ...
    def click(self, x: int, y: int) -> None: ...
    def scroll(self, amount: int) -> None: ...
    def hotkey(self, *keys: str) -> None: ...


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

    def _call(self, method: str, *args, **kwargs) -> None:
        # The production translation of the corner-slam: catch
        # pyautogui's REAL exception class here, where the library is
        # actually loaded (B4 review — the executor's name-based
        # translation remains only as the injected-driver contract).
        pg = self._gui()
        try:
            getattr(pg, method)(*args, **kwargs)
        except pg.FailSafeException as exc:
            raise AbortError("failsafe triggered (corner-slam)") from exc

    def type_text(self, text: str) -> None:
        self._call("typewrite", text, interval=0.01)

    def press(self, key: str) -> None:
        self._call("press", key)

    def click(self, x: int, y: int) -> None:
        self._call("click", x, y)

    def scroll(self, amount: int) -> None:
        self._call("scroll", amount)

    def hotkey(self, *keys: str) -> None:
        self._call("hotkey", *keys)

    def size(self) -> tuple[int, int]:
        pg = _load_pyautogui()
        w, h = pg.size()
        return (int(w), int(h))


class Launcher(Protocol):
    """The app-launch seam: pyautogui cannot launch apps, so open_app
    goes through its own injected callable (same pattern as the
    grabber and the driver)."""

    def __call__(self, name: str) -> None: ...


def _subprocess_runner(args, **kwargs):
    import subprocess  # noqa: PLC0415

    return subprocess.run(args, **kwargs)


class MacLauncher:
    """Production launcher: `open -a <name>` via subprocess in list
    form (no shell). A non-zero exit (app not found) raises
    ActionError — a failed launch must never look like success. The
    runner and platform are injected (B3 review fix) so this logic —
    the darwin guard, the returncode branch, the timeout — is itself
    testable at the seam, like every other backend here."""

    def __init__(self, runner=None, platform: str | None = None):
        import sys  # noqa: PLC0415

        self._runner = runner or _subprocess_runner
        self._platform = platform if platform is not None else sys.platform

    def __call__(self, name: str) -> None:
        if self._platform != "darwin":
            raise ActionError("open_app is macOS-only in this harness")
        import subprocess  # noqa: PLC0415

        try:
            result = self._runner(
                ["open", "-a", name],
                capture_output=True,
                text=True,
                check=False,
                timeout=10,
            )
        except subprocess.TimeoutExpired:
            # Every failure mode of this class surfaces as ActionError
            # (validation sweep) — a hung `open` must not leak a raw
            # library exception to a direct caller.
            raise ActionError(f"timed out opening app {name!r}") from None
        if result.returncode != 0:
            raise ActionError(
                f"could not open app {name!r}: {result.stderr.strip()}"
            )


def _validate_app_name(name: str) -> str:
    """App names are display names ('Notes', 'Visual Studio Code').
    Empty names, path separators, NULs and leading dashes (which
    `open` would read as flags) are refused before launch."""
    name = name.strip()
    if not name:
        raise ActionError("open_app with empty app name")
    if "/" in name or "\x00" in name or name.startswith("-"):
        raise ActionError(f"unsafe app name {name!r}")
    return name


def _parse_click(arg: str) -> tuple[int, int]:
    """Click coordinates arrive as 'x,y' from the grounding layer
    (F/C modules) — never hard-coded here. Anything malformed or
    negative is refused before the driver is touched."""
    parts = arg.split(",")
    if len(parts) != 2:
        raise ActionError(f"click needs 'x,y', got {arg!r}")
    try:
        x, y = int(parts[0]), int(parts[1])
    except ValueError:
        raise ActionError(f"click coordinates must be integers, got {arg!r}") from None
    if x < 0 or y < 0:
        raise ActionError(f"click coordinates must be non-negative, got {arg!r}")
    return x, y


def _parse_scroll(arg: str) -> int:
    """Scroll amount is a signed integer of clicks (positive = up in
    pyautogui). Zero would be a silent no-op, so it is refused."""
    try:
        amount = int(arg)
    except (TypeError, ValueError):
        raise ActionError(f"scroll needs an integer amount, got {arg!r}") from None
    if amount == 0:
        raise ActionError("scroll amount 0 would silently do nothing")
    return amount


class MacExecutor:
    """B1+B2+B3 (+C1 save mapping): type, key, click, scroll, open_app
    and save behind the Executor protocol.

    Scope: all of Module B is in — type, key, click, scroll,
    open_app, save, and the B4 failsafe (abort_check). Irreversible kinds
    (send/delete/pay/submit) are refused here as the last line — the
    Safety Gate in the Loop is upstream, but this executor cannot
    perform them. Click coordinates come from the caller (grounding);
    none are hard-coded.
    """

    def __init__(
        self,
        driver: Driver | None = None,
        screen_size: tuple[int, int] | None = None,
        launcher: Launcher | None = None,
        abort_check: Callable[[], bool] | None = None,
    ):
        self._driver = driver or PyAutoGuiDriver()
        self._launcher = launcher or MacLauncher()
        # Injected abort signal (B4): a callable returning True when
        # the user has demanded a stop. Polled before every action
        # and between type chunks. None = no abort source installed.
        self._abort_check = abort_check
        # Optional known screen size (the Loop knows it from the Frame
        # it grounded on). When known, clicks outside it are refused
        # instead of clicking off-screen silently (B2 review fix —
        # the negative side was refused, the too-large side was not).
        # When not given, the driver's own size() is used if it has
        # one (validation sweep: the bound was opt-in with no
        # production caller supplying it; the real driver knows).
        if screen_size is None:
            size = getattr(self._driver, "size", None)
            if callable(size):
                try:
                    screen_size = size()
                except Exception:
                    screen_size = None
        self._screen_size = screen_size

    def _check_abort(self) -> None:
        if self._abort_check is not None and self._abort_check():
            raise AbortError("abort signal set")

    def execute(self, action: Action) -> None:
        try:
            self._execute_inner(action)
        except (ActionError, AbortError):
            raise
        except Exception as exc:
            # pyautogui's corner-slam raises its FailSafeException
            # inside the driver; translate it into our AbortError so
            # the Loop sees a deliberate stop, not a library crash.
            if type(exc).__name__ == "FailSafeException":
                raise AbortError("failsafe triggered (corner-slam)") from exc
            raise

    def _execute_inner(self, action: Action) -> None:
        # Refusal before abort: with the abort set, an irreversible
        # kind still reports the harness's refusal — the two signals
        # stay distinct (B4 review).
        if action.kind in IRREVERSIBLE:
            raise ActionError(
                f"executor refuses irreversible action {action.kind!r}"
            )
        self._check_abort()
        if action.kind == "type":
            if not action.arg:
                raise ActionError("type action with empty text")
            if self._abort_check is None:
                self._driver.type_text(action.arg)
            else:
                for i in range(0, len(action.arg), TYPE_CHUNK_SIZE):
                    self._check_abort()
                    self._driver.type_text(action.arg[i : i + TYPE_CHUNK_SIZE])
        elif action.kind == "key":
            if not action.arg:
                raise ActionError("key action with empty key name")
            if len(action.arg) > 1 and action.arg not in VALID_KEYS:
                raise ActionError(f"unknown key name {action.arg!r}")
            self._driver.press(action.arg)
        elif action.kind == "click":
            x, y = _parse_click(action.arg)
            if self._screen_size is not None:
                w, h = self._screen_size
                if x >= w or y >= h:
                    raise ActionError(
                        f"click {x},{y} is outside the known screen {w}x{h}"
                    )
            self._driver.click(x, y)
        elif action.kind == "scroll":
            self._driver.scroll(_parse_scroll(action.arg))
        elif action.kind == "save":
            # Save is not a primitive on a real desktop — it is the
            # Cmd+S chord (C1 decision: mapped here, in the executor,
            # so planners stay backend-agnostic).
            self._driver.hotkey("command", "s")
        elif action.kind == "open_app":
            name = _validate_app_name(action.arg)
            try:
                self._launcher(name)
            except (ActionError, AbortError):
                raise
            except Exception as exc:
                raise ActionError(f"launch of {name!r} failed: {exc}") from exc
        else:
            raise ActionError(
                f"MacExecutor does not support {action.kind!r} "
                "(scope: type, key, click, scroll, open_app, save)"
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
