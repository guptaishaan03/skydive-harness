import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from _images import make_png

from harness.perception import CaptureError, MacPerception

BLACK = make_png((0, 0, 0))
WHITE = make_png((255, 255, 255))
BLACK_1PX = make_png((0, 0, 0), rect=(0, 0, 1, 1, (10, 10, 10)))
WINDOW_A = make_png((0, 0, 0), rect=(0, 0, 16, 16, (255, 255, 255)))
WINDOW_B = make_png((0, 0, 0), rect=(32, 32, 16, 16, (255, 255, 255)))
NOISY_A = make_png((30, 30, 30), rect=(8, 8, 24, 24, (220, 220, 220)),
                   noise=3, seed=1)
NOISY_B = make_png((30, 30, 30), rect=(8, 8, 24, 24, (220, 220, 220)),
                   noise=3, seed=2)
GRAY_100 = make_png((100, 100, 100))
GRAY_104 = make_png((104, 104, 104))
GRAY_127 = make_png((127, 127, 127))
GRAY_128 = make_png((128, 128, 128))
GRAY_140 = make_png((140, 140, 140))


class Sequence:
    def __init__(self, *images):
        self.images = list(images)

    def __call__(self):
        return self.images.pop(0)


def test_static_screen_returns_none_after_first():
    perc = MacPerception(grabber=Sequence(BLACK, BLACK, BLACK))
    assert perc.capture() is not None
    assert perc.capture() is None
    assert perc.capture() is None
    assert perc.skips == 2  # counter contract (restored by the sweep)


def test_noisy_static_screen_returns_none():
    # Real static screens are near-identical, not bit-identical.
    perc = MacPerception(grabber=Sequence(NOISY_A, NOISY_B))
    assert perc.capture() is not None
    assert perc.capture() is None


def test_real_change_returns_a_frame():
    perc = MacPerception(grabber=Sequence(BLACK, WHITE))
    first = perc.capture()
    second = perc.capture()
    assert second is not None
    assert second.digest != first.digest


def test_window_move_returns_one_frame():
    # The ticket's own acceptance case: a small window moving over a
    # mostly static screen is a change.
    perc = MacPerception(grabber=Sequence(WINDOW_A, WINDOW_B))
    assert perc.capture() is not None
    assert perc.capture() is not None


def test_tiny_noise_is_not_a_change():
    perc = MacPerception(grabber=Sequence(BLACK, BLACK_1PX))
    assert perc.capture() is not None
    assert perc.capture() is None


def test_small_brightness_shift_is_not_a_change():
    perc = MacPerception(grabber=Sequence(GRAY_100, GRAY_104))
    assert perc.capture() is not None
    assert perc.capture() is None


def test_brightness_boundary_crossing_is_not_spurious():
    # 127 -> 128 crosses a power-of-two bit boundary; the A3 review
    # showed the old packed-int hash flipped 8 bits here and reported
    # a change for a 1-level shift. It must not.
    perc = MacPerception(grabber=Sequence(GRAY_127, GRAY_128))
    assert perc.capture() is not None
    assert perc.capture() is None


def test_large_brightness_shift_is_a_change():
    perc = MacPerception(grabber=Sequence(GRAY_100, GRAY_140))
    assert perc.capture() is not None
    assert perc.capture() is not None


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
