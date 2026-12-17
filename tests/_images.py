"""Shared synthetic-image factory for perception tests (one factory,
per the A3 code-review: two near-identical ones had grown in two
test files)."""
import io
import random

from PIL import Image


def make_png(color=(0, 0, 0), size=(64, 64), rect=None, noise=0, seed=7):
    img = Image.new("RGB", size, color)
    if rect:
        x, y, w, h, rect_color = rect
        for px in range(x, x + w):
            for py in range(y, y + h):
                img.putpixel((px, py), rect_color)
    if noise:
        rng = random.Random(seed)
        px = img.load()
        for x in range(size[0]):
            for y in range(size[1]):
                r, g, b = px[x, y]
                d = rng.randint(-noise, noise)
                px[x, y] = (max(0, min(255, r + d)),) * 3
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()
