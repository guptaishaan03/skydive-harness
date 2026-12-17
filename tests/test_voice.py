import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from harness.actions import VirtualExecutor
from harness.loop import AgentLoop
from harness.perception import VirtualPerception
from harness.planner import RulePlanner
from harness.virtual_app import VirtualNotesApp
from harness.voice import (
    FakeTranscriber,
    PartialTranscript,
    TranscriptError,
    final_text,
    note_task_from_speech,
)


def test_fake_yields_scripted_partials_in_order_ending_final():
    fake = FakeTranscriber(["buy", "buy milk"])
    heard = list(fake.transcribe())
    assert [p.text for p in heard] == ["buy", "buy milk"]
    assert heard[0].is_final is False
    assert heard[-1].is_final is True


def test_final_text_returns_only_the_final_revision():
    fake = FakeTranscriber(["buy", "buy milk", "buy oat milk"])
    assert final_text(fake.transcribe()) == "buy oat milk"


def test_stream_ending_without_a_final_raises():
    partials = iter([PartialTranscript("buy", is_final=False)])
    with pytest.raises(TranscriptError):
        final_text(partials)


def test_empty_final_text_raises():
    fake = FakeTranscriber([""])
    with pytest.raises(TranscriptError):
        final_text(fake.transcribe())


def test_loop_consumes_fake_spoken_instruction_end_to_end():
    # D1 acceptance: a fake spoken instruction drives the Loop on the
    # virtual backend; the note that lands is the FINAL transcript —
    # the partial revisions never reach the desktop.
    app = VirtualNotesApp()
    loop = AgentLoop(
        perception=VirtualPerception(app),
        executor=VirtualExecutor(app),
        planner=RulePlanner(),
    )
    fake = FakeTranscriber(["buy", "buy milk", "buy oat milk"])
    task = note_task_from_speech(fake)
    result = loop.run(task)
    assert result.passed is True
    assert app.saved == "buy oat milk"


def test_final_text_strips_surrounding_whitespace():
    fake = FakeTranscriber(["  buy milk  "])
    assert final_text(fake.transcribe()) == "buy milk"


def test_anything_after_the_final_raises():
    stream = iter([
        PartialTranscript("buy milk", is_final=True),
        PartialTranscript("and eggs", is_final=True),
    ])
    with pytest.raises(TranscriptError):
        final_text(stream)
