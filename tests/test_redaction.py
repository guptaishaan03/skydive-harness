import io
import sys
from pathlib import Path

import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from _images import make_png

from harness.perception import MacPerception
from harness.redaction import BlurRedactor, MaskRedactor, Region, mask_regions

WHITE = make_png((255, 255, 255))
REGION = Region(x=8, y=8, width=16, height=16)


def as_image(image_bytes):
    return Image.open(io.BytesIO(image_bytes)).convert("RGB")


def test_masked_region_is_black_outside_untouched():
    out = as_image(mask_regions(WHITE, [REGION]))
    assert out.getpixel((10, 10)) == (0, 0, 0)
    assert out.getpixel((40, 40)) == (255, 255, 255)


def test_masking_is_pure_local_original_untouched():
    # The acceptance, stated at the public seam: masking produces the
    # sent image; the local original bytes are not modified.
    sent = mask_regions(WHITE, [REGION])
    assert as_image(sent).getpixel((10, 10)) == (0, 0, 0)
    assert as_image(WHITE).getpixel((10, 10)) == (255, 255, 255)


def test_no_regions_returns_image_unchanged():
    assert mask_regions(WHITE, []) == WHITE


def test_out_of_bounds_region_raises():
    with pytest.raises(ValueError):
        mask_regions(WHITE, [Region(x=1000, y=0, width=10, height=10)])


def test_negative_size_region_raises():
    with pytest.raises(ValueError):
        mask_regions(WHITE, [Region(x=0, y=0, width=-5, height=10)])


def test_blur_redactor_changes_region_without_blacking_it():
    # A checkerboard inside the region: blurring a *solid* region
    # changes nothing (uniform stays uniform), so the pattern is what
    # makes blur observable.
    img = Image.new("RGB", (64, 64), (255, 255, 255))
    for x in range(8, 24):
        for y in range(8, 24):
            img.putpixel((x, y), (255, 0, 0) if (x + y) % 2 else (255, 255, 255))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    out = as_image(BlurRedactor([REGION], radius=6)(buf.getvalue()))
    inside = out.getpixel((16, 16))
    assert inside not in ((255, 0, 0), (255, 255, 255), (0, 0, 0))
    assert out.getpixel((40, 40)) == (255, 255, 255)


def test_perception_applies_pluggable_redactor_to_sent_frame():
    perc = MacPerception(grabber=lambda: WHITE, redactor=MaskRedactor([REGION]))
    frame = perc.capture()
    assert as_image(frame.image).getpixel((10, 10)) == (0, 0, 0)
    assert as_image(frame.image).getpixel((40, 40)) == (255, 255, 255)


def test_change_inside_masked_region_still_captures_but_sends_masked():
    # A4 review correction: change detection runs on the raw screen
    # (A3's contract); redaction applies only to what leaves. A change
    # inside a masked region triggers a capture, and the Frame that
    # leaves is masked.
    before = make_png((255, 255, 255))
    after = make_png((255, 255, 255), rect=(8, 8, 16, 16, (200, 30, 30)))
    images = iter([before, after])
    perc = MacPerception(
        grabber=lambda: next(images), redactor=MaskRedactor([REGION])
    )
    assert perc.capture() is not None
    frame = perc.capture()
    assert frame is not None
    assert as_image(frame.image).getpixel((10, 10)) == (0, 0, 0)
