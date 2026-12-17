import hashlib
import io
import sys
from pathlib import Path

import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from harness.perception import CaptureError, MacPerception
from harness.types import Frame


def _png(color):
    buf = io.BytesIO()
    Image.new("RGB", (32, 32), color).save(buf, format="PNG")
    return buf.getvalue()


PNG = _png((0, 0, 0))
PNG2 = _png((255, 255, 255))


def fake_grabber():
    return PNG


def test_capture_returns_nonempty_frame():
    frame = MacPerception(grabber=fake_grabber).capture()
    assert frame is not None
    assert frame.image


def test_digest_matches_image():
    frame = MacPerception(grabber=fake_grabber).capture()
    expected = hashlib.sha256(frame.image).hexdigest()[:16]
    assert frame.digest == expected


def test_seq_increments_per_capture():
    # A3 note: seq increments per RETURNED frame, so the two grabs here
    # are different images (identical grabs now return None — see
    # test_change_detection.py).
    images = iter([PNG, PNG2])
    perc = MacPerception(grabber=lambda: next(images))
    assert perc.capture().seq == 0
    assert perc.capture().seq == 1


def test_empty_grab_raises_never_empty_frame():
    perc = MacPerception(grabber=lambda: b"")
    with pytest.raises(CaptureError):
        perc.capture()


def test_virtual_frame_digest_unchanged():
    # Regression guard: text-only frames keep the pre-A2 digest.
    frame = Frame(text="notes app open | buffer: ''")
    expected = hashlib.sha256(frame.text.encode()).hexdigest()[:16]
    assert frame.digest == expected
    assert frame.image is None
