from __future__ import annotations

from typing import Protocol

from .types import Frame
from .virtual_app import VirtualNotesApp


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
