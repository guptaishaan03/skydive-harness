"""Shared test doubles for the executor seam (extracted per the B2
code-review: two per-file FakeDrivers for the same protocol would
drift as the protocol grows)."""

from dataclasses import replace

from tests._images import make_png


class StubbedMacScreen:
    """C1's stubbed screen, honestly named: a scripted grabber whose
    images alternate black/white (so change detection fires on every
    capture) paired with scripted frame text. The text stands in for
    the vision/OCR description F2 will produce — nothing here is a
    real Mac screen."""

    def __init__(self, texts):
        self._texts = list(texts)
        self._index = 0
        self._grab_count = 0
        self.current_text = ""

    def grabber(self):
        self._grab_count += 1
        shade = 255 if self._grab_count % 2 else 0
        return make_png((shade, shade, shade))

    def next_text(self):
        if self._index < len(self._texts):
            self.current_text = self._texts[self._index]
            self._index += 1
        return self.current_text


def make_stubbed_loop(texts):
    """A full Loop on the Mac backends against a StubbedMacScreen.
    Returns (loop, driver, launcher) so tests can observe the seams."""
    from harness.actions import MacExecutor
    from harness.loop import AgentLoop
    from harness.perception import MacPerception
    from harness.planner import RulePlanner

    screen = StubbedMacScreen(texts)
    perception = StubbedTextPerception(
        MacPerception(grabber=screen.grabber), screen
    )
    driver = FakeDriver()
    launcher = FakeLauncher()
    loop = AgentLoop(
        perception=perception,
        executor=MacExecutor(driver=driver, launcher=launcher),
        planner=RulePlanner(),
    )
    return loop, driver, launcher


class StubbedTextPerception:
    """Wraps MacPerception and attaches the stubbed screen's scripted
    text to each returned Frame (MacPerception frames carry text=""
    by design; the Loop verifies against text). Known stub artefact:
    current() can carry the previous step's text, since the script
    advances only on capture() — disclosed, not hidden."""

    def __init__(self, inner, screen):
        self._inner = inner
        self._screen = screen

    def capture(self):
        frame = self._inner.capture()
        if frame is None:
            return None
        return replace(frame, text=self._screen.next_text())

    def current(self):
        return replace(self._inner.current(), text=self._screen.current_text)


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

    def __init__(self, buffer=None, window=None, screen=None):
        self.calls = []
        self.buffer = buffer
        self.window = window
        self._screen = screen

    def size(self):
        return self._screen

    def type_text(self, text):
        self.calls.append(("type", text))
        if self.buffer is not None:
            self.buffer.append(text)

    def press(self, key):
        self.calls.append(("key", key))

    def hotkey(self, *keys):
        self.calls.append(("hotkey", tuple(keys)))

    def click(self, x, y):
        self.calls.append(("click", x, y))
        if self.window is not None:
            self.window.click(x, y)

    def scroll(self, amount):
        self.calls.append(("scroll", amount))
        if self.window is not None:
            self.window.scroll(amount)
