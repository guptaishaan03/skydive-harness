from __future__ import annotations


class VirtualNotesApp:
    """A minimal notes app standing in for a real desktop app.

    It exists so the loop can be proven end to end (and in CI) without a
    display. The real backend drives an actual app through the same
    open/type/save surface.
    """

    def __init__(self, flaky_type_once: bool = False):
        self.is_open = False
        self.buffer = ""
        self.saved = ""
        self._flaky_type_once = flaky_type_once
        self._type_calls = 0

    def open(self) -> None:
        self.is_open = True

    def type_text(self, text: str) -> None:
        if not self.is_open:
            return
        self._type_calls += 1
        if self._flaky_type_once and self._type_calls == 1:
            return  # simulated dropped action: verify must catch this
        self.buffer += text

    def save(self) -> None:
        if self.is_open:
            self.saved = self.buffer

    def render(self) -> str:
        if not self.is_open:
            return "desktop: notes app closed"
        state = f"notes app open | buffer: {self.buffer!r}"
        if self.saved:
            state += f" | saved: {self.saved!r}"
        return state
