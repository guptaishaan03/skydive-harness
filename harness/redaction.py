"""A4 — Frame redaction hook.

A pluggable step: a Redactor is any callable that takes a Frame's
image bytes and returns the bytes that may leave the machine. Two are
built in — Mask (black fill: deterministic, obviously visible in
review) and Blur. Redaction is pure: the local original is never
modified; only the sent image is produced from it.
"""
from __future__ import annotations

import io
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class Region:
    """A rectangle in image pixel coordinates (origin top-left)."""

    x: int
    y: int
    width: int
    height: int

    def fits(self, image_width: int, image_height: int) -> bool:
        return (
            self.width > 0
            and self.height > 0
            and self.x >= 0
            and self.y >= 0
            and self.x + self.width <= image_width
            and self.y + self.height <= image_height
        )

    @property
    def box(self) -> list[int]:
        """Inclusive corners, for PIL's ImageDraw.rectangle (which
        includes its right/lower edges)."""
        return [self.x, self.y, self.x + self.width - 1, self.y + self.height - 1]

    @property
    def crop_box(self) -> tuple[int, int, int, int]:
        """Exclusive corners, for PIL's Image.crop (which excludes
        its right/lower edges). box and crop_box describe the SAME
        region — the one-pixel difference the validation sweep found
        between Mask and Blur was the two PIL conventions, made
        explicit here rather than accidental."""
        return (self.x, self.y, self.x + self.width, self.y + self.height)


class Redactor(Protocol):
    def __call__(self, image_bytes: bytes) -> bytes: ...


def _open(image_bytes: bytes, regions: list[Region]):
    from PIL import Image  # noqa: PLC0415

    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    for r in regions:
        if not r.fits(img.width, img.height):
            raise ValueError(
                f"region {r} does not fit inside {img.width}x{img.height}"
            )
    return img


def _save(img) -> bytes:
    out = io.BytesIO()
    img.save(out, format="PNG")
    return out.getvalue()


def mask_regions(image_bytes: bytes, regions: list[Region]) -> bytes:
    if not regions:
        return image_bytes
    from PIL import ImageDraw  # noqa: PLC0415

    img = _open(image_bytes, regions)
    draw = ImageDraw.Draw(img)
    for r in regions:
        draw.rectangle(r.box, fill=(0, 0, 0))
    return _save(img)


def blur_regions(image_bytes: bytes, regions: list[Region], radius: int = 12) -> bytes:
    if not regions:
        return image_bytes
    from PIL import ImageFilter  # noqa: PLC0415

    img = _open(image_bytes, regions)
    for r in regions:
        img.paste(
            img.crop(r.crop_box).filter(ImageFilter.GaussianBlur(radius)),
            r.crop_box,
        )
    return _save(img)


@dataclass(frozen=True)
class MaskRedactor:
    regions: list[Region]

    def __call__(self, image_bytes: bytes) -> bytes:
        return mask_regions(image_bytes, self.regions)


@dataclass(frozen=True)
class BlurRedactor:
    regions: list[Region]
    radius: int = 12

    def __call__(self, image_bytes: bytes) -> bytes:
        return blur_regions(image_bytes, self.regions, self.radius)
