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


def average_hash(image_bytes: bytes) -> int:
    """64-bit perceptual hash (aHash): 8x8 grayscale, bit = pixel above
    the mean. Similar images hash close (small Hamming distance), which
    is what makes change detection tolerant of tiny noise."""
    import io  # noqa: PLC0415

    from PIL import Image  # noqa: PLC0415

    img = Image.open(io.BytesIO(image_bytes)).convert("L").resize((8, 8))
    pixels = list(img.getdata())
    mean = sum(pixels) / len(pixels)
    value = 0
    for p in pixels:
        value = (value << 1) | (1 if p > mean else 0)
    # Pure aHash is degenerate on flat images (solid black and solid
    # white both hash to 0, since no pixel is above the mean), so the
    # mean brightness rides in the low byte: flat-but-different screens
    # differ, 1-pixel noise moves the mean by <1 and stays close.
    return (value << 8) | int(mean)


def _hamming(a: int, b: int) -> int:
    return bin(a ^ b).count("1")


class MacPerception:
    """Real-screen capture (A2) with change detection (A3).

    The grabber is injected so CI tests this with a fake — no Mac and
    no mss needed. capture() returns a Frame only when the screen
    changed beyond `threshold` (aHash Hamming distance); an unchanged
    or noise-only screen returns None. Redaction is A4.
    """

    def __init__(
        self,
        grabber: Callable[[], bytes] | None = None,
        threshold: int = 5,
    ):
        self._grabber = grabber or _mss_grabber
        self._threshold = threshold
        self._seq = 0
        self._last_hash: int | None = None
        self.captures = 0
        self.skips = 0

    def capture(self) -> Frame | None:
        image = self._grabber()
        if not image:
            raise CaptureError("screen grab returned no image bytes")
        digest_hash = average_hash(image)
        if (
            self._last_hash is not None
            and _hamming(digest_hash, self._last_hash) <= self._threshold
        ):
            self.skips += 1
            return None
        self._last_hash = digest_hash
        frame = Frame(text="", seq=self._seq, image=image)
        self._seq += 1
        self.captures += 1
        return frame
