from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol

from .redaction import Redactor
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

    def current(self) -> Frame:
        """The most recent frame (grabbing one first if none exists).
        A first grab sets the change-detection baseline; current()
        never suppresses or duplicates the next genuine change."""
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


@dataclass(frozen=True)
class Fingerprint:
    """Perceptual fingerprint of a Frame: a 64-bit shape hash (aHash)
    plus the mean brightness, kept as two separate quantities.

    A3's code-review found the original packed-int version (shape and
    mean in one int, one Hamming threshold) was non-monotonic: a
    1-level brightness shift crossing a power-of-two boundary flipped
    8 bits and read as a big change, while a 31-level shift flipped
    fewer. Shape and brightness now each get their own threshold.
    """

    shape: int
    mean: float

    def changed_from(
        self, other: Fingerprint, shape_threshold: int, brightness_delta: float
    ) -> bool:
        shape_distance = bin(self.shape ^ other.shape).count("1")
        return (
            shape_distance > shape_threshold
            or abs(self.mean - other.mean) > brightness_delta
        )


def fingerprint(image_bytes: bytes) -> Fingerprint:
    import io  # noqa: PLC0415

    from PIL import Image  # noqa: PLC0415

    img = Image.open(io.BytesIO(image_bytes)).convert("L").resize((8, 8))
    pixels = list(img.getdata())
    mean = sum(pixels) / len(pixels)
    shape = 0
    for p in pixels:
        shape = (shape << 1) | (1 if p > mean else 0)
    return Fingerprint(shape=shape, mean=mean)


class MacPerception:
    """Real-screen capture (A2) with change detection (A3).

    The grabber is injected so CI tests this with a fake — no Mac and
    no mss needed. capture() returns a Frame only when the screen
    changed (see Fingerprint.changed_from); an unchanged or noise-only
    screen returns None. Redaction is A4.
    """

    def __init__(
        self,
        grabber: Callable[[], bytes] | None = None,
        shape_threshold: int = 5,
        brightness_delta: float = 8.0,
        redactor: Redactor | None = None,
    ):
        self._grabber = grabber or _mss_grabber
        self._shape_threshold = shape_threshold
        self._brightness_delta = brightness_delta
        self._redactor = redactor
        self._seq = 0
        self._last: Fingerprint | None = None
        self._last_frame: Frame | None = None
        self.captures = 0
        self.skips = 0

    def _frame_from(self, raw: bytes) -> Frame:
        """Build the returned Frame for a grab: redaction (A4) applies
        only here — to a Frame that is actually returned, the send
        path — and the raw image is not retained on this object."""
        image = self._redactor(raw) if self._redactor else raw
        frame = Frame(text="", seq=self._seq, image=image)
        self._seq += 1
        self.captures += 1
        self._last_frame = frame
        return frame

    def current(self) -> Frame:
        """The last returned Frame; on first call, one grab that also
        sets the change-detection baseline — so a following capture()
        of the same screen returns None and a genuine change still
        returns a Frame (C1, regression-tested)."""
        if self._last_frame is not None:
            return self._last_frame
        raw = self._grabber()
        if not raw:
            raise CaptureError("screen grab returned no image bytes")
        self._last = fingerprint(raw)
        return self._frame_from(raw)

    def capture(self) -> Frame | None:
        raw = self._grabber()
        if not raw:
            raise CaptureError("screen grab returned no image bytes")
        # Change detection runs on the raw screen (A3's contract).
        current = fingerprint(raw)
        if self._last is not None and not current.changed_from(
            self._last, self._shape_threshold, self._brightness_delta
        ):
            self.skips += 1
            return None
        self._last = current
        return self._frame_from(raw)
