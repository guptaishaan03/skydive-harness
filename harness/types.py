from __future__ import annotations

import hashlib
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Frame:
    """One perception snapshot. `text` is the screen's readable state —
    for the virtual backend it's the rendered app; for a real backend it
    will be screenshot hash + OCR/vision description."""

    text: str
    seq: int = 0
    image: bytes | None = None

    @property
    def digest(self) -> str:
        # Image frames hash the image; text-only frames hash the text
        # exactly as before A2, so virtual-backend digests are stable.
        if self.image is not None:
            return hashlib.sha256(self.image).hexdigest()[:16]
        return hashlib.sha256(self.text.encode()).hexdigest()[:16]


@dataclass(frozen=True)
class Action:
    kind: str  # open_app | type | key | click | scroll | save | send | delete | pay | submit
    arg: str = ""


IRREVERSIBLE = {"send", "delete", "pay", "submit"}


@dataclass
class Step:
    action: Action
    expect: str  # substring that must appear in the post-action frame


@dataclass
class StepResult:
    step: Step
    attempts: int
    passed: bool
    aborted: bool = False
    before: str = ""
    after: str = ""


@dataclass
class RunResult:
    task: str
    passed: bool
    aborted: bool = False
    steps: list[StepResult] = field(default_factory=list)
    latency_ms: float = 0.0
    transcript: list[dict] = field(default_factory=list)
