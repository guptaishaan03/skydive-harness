from __future__ import annotations

from collections.abc import Callable
from typing import Protocol

from .types import Frame
from .virtual_app import VirtualNotesApp


class CaptureError(RuntimeError):
    """A grab produced nothing usable. Raised, never papered over with
    an empty frame that would look valid downstream (honesty rule)."""


class Perception(Protocol):
    def capture(self) -> Frame | None:
        """Return a new frame, or None when nothing changed since the
        last returned frame (change-triggered, not constant frames)."""
        ...


class VirtualPerception:
    """Change-triggered perception over the virtual app."""

    def __init__(self, app: VirtualNotesApp):
        self.app = app
        self._last_digest: str | None = None
        self._seq = 0
        self.captures = 0
        self.skips = 0

    def capture(self) -> Frame | None:
        frame = Frame(text=self.app.render(), seq=self._seq)
        if frame.digest == self._last_digest:
            self.skips += 1
            return None
        self._last_digest = frame.digest
        self._seq += 1
        self.captures += 1
        return frame

    def current(self) -> Frame:
        return Frame(text=self.app.render(), seq=self._seq)


def _mss_grabber() -> bytes:
    import mss  # noqa: PLC0415
    from mss.tools import to_png  # noqa: PLC0415

    with mss.mss() as sct:
        shot = sct.grab(sct.monitors[1])
    return to_png(shot.rgb, shot.size)


class MacPerception:
    """Single-frame capture from a real screen (A2).

    The grabber is injected so CI tests this with a fake — no Mac and
    no mss needed. A2 always returns a Frame on capture(); change
    detection is A3, redaction is A4.
    """

    def __init__(self, grabber: Callable[[], bytes] | None = None):
        self._grabber = grabber or _mss_grabber
        self._seq = 0

    def capture(self) -> Frame:
        image = self._grabber()
        if not image:
            raise CaptureError("screen grab returned no image bytes")
        frame = Frame(text="", seq=self._seq, image=image)
        self._seq += 1
        return frame
