import io
import sys
from pathlib import Path

import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from harness.perception import CaptureError, MacPerception, average_hash


def png(color, size=(64, 64), tweak=None):
    img = Image.new("RGB", size, color)
    if tweak:
        img.putpixel(tweak[0], tweak[1])
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


BLACK = png((0, 0, 0))
WHITE = png((255, 255, 255))
BLACK_1PX = png((0, 0, 0), tweak=((0, 0), (10, 10, 10)))


class Sequence:
    def __init__(self, *images):
        self.images = list(images)

    def __call__(self):
        return self.images.pop(0)


def test_static_screen_returns_none_after_first():
    perc = MacPerception(grabber=Sequence(BLACK, BLACK, BLACK, BLACK))
    assert perc.capture() is not None
    assert perc.capture() is None
    assert perc.capture() is None
    assert perc.skips == 2


def test_real_change_returns_a_frame():
    perc = MacPerception(grabber=Sequence(BLACK, WHITE))
    first = perc.capture()
    second = perc.capture()
    assert second is not None
    assert second.digest != first.digest


def test_tiny_noise_is_not_a_change():
    perc = MacPerception(grabber=Sequence(BLACK, BLACK_1PX))
    assert perc.capture() is not None
    assert perc.capture() is None


def test_seq_increments_only_on_returned_frames():
    perc = MacPerception(grabber=Sequence(BLACK, BLACK, WHITE))
    assert perc.capture().seq == 0
    assert perc.capture() is None
    assert perc.capture().seq == 1


def test_empty_grab_still_raises_after_a_frame():
    perc = MacPerception(grabber=Sequence(BLACK, b""))
    assert perc.capture() is not None
    with pytest.raises(CaptureError):
        perc.capture()


def test_average_hash_distance_orders_changes():
    assert average_hash(BLACK) == average_hash(BLACK)
    assert average_hash(BLACK) != average_hash(WHITE)
