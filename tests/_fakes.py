"""Shared test doubles for the executor seam (extracted per the B2
code-review: two per-file FakeDrivers for the same protocol would
drift as the protocol grows)."""


class FakeWindow:
    """A stand-in control: a button occupying a rectangle, plus a
    scroll offset. State changes here are how the seam tests observe
    that a click/scroll reached the 'screen'."""

    def __init__(self):
        self.button = (100, 100, 160, 140)  # x1, y1, x2, y2
        self.pressed = False
        self.scroll_offset = 0

    def click(self, x, y):
        x1, y1, x2, y2 = self.button
        if x1 <= x <= x2 and y1 <= y <= y2:
            self.pressed = True

    def scroll(self, amount):
        self.scroll_offset += amount


class FakeLauncher:
    """Records launched app names and tracks the frontmost app;
    fail=True simulates the OS refusing (app not found)."""

    def __init__(self, fail=False):
        self.calls = []
        self.frontmost = None
        self.fail = fail

    def __call__(self, name):
        self.calls.append(name)
        if self.fail:
            raise RuntimeError(f"cannot open {name}")
        self.frontmost = name


class FakeDriver:
    """Records every call; optionally types into a text buffer and/or
    acts on a FakeWindow."""

    def __init__(self, buffer=None, window=None):
        self.calls = []
        self.buffer = buffer
        self.window = window

    def type_text(self, text):
        self.calls.append(("type", text))
        if self.buffer is not None:
            self.buffer.append(text)

    def press(self, key):
        self.calls.append(("key", key))

    def click(self, x, y):
        self.calls.append(("click", x, y))
        if self.window is not None:
            self.window.click(x, y)

    def scroll(self, amount):
        self.calls.append(("scroll", amount))
        if self.window is not None:
            self.window.scroll(amount)
