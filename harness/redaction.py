"""A4 — Frame redaction hook.

Regions of a Frame can be masked before the Frame ever leaves the
machine (to a model, a log, a transcript). Masking is a black fill:
deterministic and obviously visible in review, unlike a blur that can
leak shapes. The local original is never modified — masking produces
the *sent* image only.
"""
from __future__ import annotations

import io
from dataclasses import dataclass


@dataclass(frozen=True)
class Region:
    """A rectangle in image pixel coordinates (origin top-left)."""

    x: int
    y: int
    width: int
    height: int


def apply_masks(image_bytes: bytes, regions: list[Region]) -> bytes:
    if not regions:
        return image_bytes
    from PIL import Image, ImageDraw  # noqa: PLC0415

    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    for r in regions:
        if (
            r.width <= 0
            or r.height <= 0
            or r.x < 0
            or r.y < 0
            or r.x + r.width > img.width
            or r.y + r.height > img.height
        ):
            raise ValueError(
                f"mask region {r} does not fit inside {img.width}x{img.height}"
            )
    draw = ImageDraw.Draw(img)
    for r in regions:
        draw.rectangle(
            [r.x, r.y, r.x + r.width - 1, r.y + r.height - 1], fill=(0, 0, 0)
        )
    out = io.BytesIO()
    img.save(out, format="PNG")
    return out.getvalue()
