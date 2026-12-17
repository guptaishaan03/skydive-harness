import io
import sys
from pathlib import Path

import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from _images import make_png

from harness.perception import MacPerception
from harness.redaction import Region, apply_masks

WHITE = make_png((255, 255, 255))
REGION = Region(x=8, y=8, width=16, height=16)


def pixels(image_bytes):
    return Image.open(io.BytesIO(image_bytes)).convert("RGB")


def test_masked_region_is_black_outside_untouched():
    out = pixels(apply_masks(WHITE, [REGION]))
    assert out.getpixel((10, 10)) == (0, 0, 0)
    assert out.getpixel((40, 40)) == (255, 255, 255)


def test_no_regions_returns_image_unchanged():
    assert apply_masks(WHITE, []) == WHITE


def test_out_of_bounds_region_raises():
    with pytest.raises(ValueError):
        apply_masks(WHITE, [Region(x=1000, y=0, width=10, height=10)])


def test_negative_size_region_raises():
    with pytest.raises(ValueError):
        apply_masks(WHITE, [Region(x=0, y=0, width=-5, height=10)])


def test_perception_masks_sent_frame_but_keeps_local_raw():
    perc = MacPerception(grabber=lambda: WHITE, masks=[REGION])
    frame = perc.capture()
    assert pixels(frame.image).getpixel((10, 10)) == (0, 0, 0)
    # The local original is untouched — only what leaves is masked.
    assert pixels(perc.last_raw).getpixel((10, 10)) == (255, 255, 255)


def test_change_inside_masked_region_does_not_trigger():
    before = make_png((255, 255, 255))
    after = make_png((255, 255, 255), rect=(8, 8, 16, 16, (200, 30, 30)))
    images = iter([before, after])
    perc = MacPerception(grabber=lambda: next(images), masks=[REGION])
    assert perc.capture() is not None
    assert perc.capture() is None
