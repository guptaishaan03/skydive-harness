"""D1: the speech-to-text seam and a scripted fake.

Voice enters the harness as a stream of Partial Transcripts (see
GLOSSARY) that revise as more speech arrives; only a final revision
may become a Task. Real providers (microphone capture is D2, Whisper
is D3, live partial streaming is D4) implement the same Transcriber
protocol, so the Loop and its tests never change when the fake is
swapped for a microphone.
"""
from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from typing import Protocol

from .planner import NoteTask


class TranscriptError(Exception):
    """The speech stream ended without a usable final transcript."""


@dataclass(frozen=True)
class PartialTranscript:
    """One revision of an in-progress utterance. Provisional until
    is_final — partials may be revised or withdrawn entirely, so
    nothing downstream of a partial is ever committed to the desktop
    (speculation, when it comes in Module E, is bounded by the Safety
    Gate for exactly this reason)."""

    text: str
    is_final: bool = False


class Transcriber(Protocol):
    def transcribe(self) -> Iterator[PartialTranscript]:
        """Yield Partial Transcripts for one utterance, ending with
        exactly one whose is_final is True."""
        ...


class FakeTranscriber:
    """Scripted Transcriber for tests and CI: each string is one
    revision of the utterance, the last is final. Revisions replace
    the whole text (that is how real streaming STT revises), so a
    script of ["buy", "buy milk"] means the speaker's words settled
    on "buy milk"."""

    def __init__(self, revisions: list[str]):
        if not revisions:
            raise ValueError("FakeTranscriber needs at least one revision")
        self._revisions = list(revisions)

    def transcribe(self) -> Iterator[PartialTranscript]:
        last = len(self._revisions) - 1
        for i, text in enumerate(self._revisions):
            yield PartialTranscript(text=text, is_final=(i == last))


def final_text(stream: Iterator[PartialTranscript]) -> str:
    """Consume a transcript stream to its final revision and return
    its text, stripped. The contract is exactly one final, at the
    end: a stream with no final, an empty final, or anything after
    the final raises TranscriptError — silence is not an instruction,
    and a provider that keeps talking after 'final' is broken, not
    creative (D1 review: the contract word 'exactly' is now enforced,
    not just documented)."""
    for partial in stream:
        if partial.is_final:
            text = partial.text.strip()
            if not text:
                raise TranscriptError("final transcript is empty")
            if next(stream, None) is not None:
                raise TranscriptError("transcript continued after the final")
            return text
    raise TranscriptError("transcript stream ended without a final")


def note_task_from_speech(transcriber: Transcriber) -> NoteTask:
    """The D1 bridge: one spoken instruction becomes the note task.
    Later voice tickets generalise instruction parsing; here the
    final transcript IS the note text, end to end."""
    return NoteTask(text=final_text(transcriber.transcribe()))
