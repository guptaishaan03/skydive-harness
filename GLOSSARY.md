# Glossary — skydive-harness

Domain language only, no implementation details. Terms are canonical:
use these words in specs, tickets, tests, and code.

- **Harness** — everything around the model: perception, action tools,
  context, verification, safety, routing. The product.
- **Model** — the swappable reasoning/vision engine underneath. Never
  "the agent" on its own; the harness + model together act.
- **Frame** — one perception snapshot of the screen at a moment.
- **Change-triggered capture** — taking a new Frame only when the screen
  changed, never on a fixed timer.
- **Grounding** — turning an intent ("the Compose button") into concrete
  screen coordinates.
- **Action** — one atomic desktop operation: click, type, key, scroll,
  open, save.
- **Step** — an Action plus the expectation that must hold after it.
- **Verify** — checking the post-Action Frame against the Step's
  expectation. A Step is not done until Verified.
- **Safety gate** — the pause before an Irreversible Action, requiring
  explicit human approval.
- **Irreversible Action** — one that cannot be cleanly undone: send,
  delete, pay, submit.
- **Speculative execution** — beginning the predictable, reversible
  prefix of an instruction from a Partial Transcript. Never crosses a
  Safety Gate.
- **Transcriber** — the speech-to-text seam: yields a stream of Partial Transcripts for one utterance, ending with exactly one final revision. Providers are swappable (fake in CI, microphone/Whisper on a real machine).
- **Partial Transcript** — one revision of an utterance's speech-to-text
  output. Revisions are provisional while the speaker is mid-sentence;
  the stream's last revision is marked final, and only it may become
  an instruction.
- **Transcript** (run) — the full, ordered record of a run: instruction,
  Frames, Actions, Verifications. The user can defend it line by line.
- **Redaction** — transforming a Frame's image before it leaves the
  machine, so sensitive content never reaches a model or a log.
- **Mask** — a Redaction that fills a Region with black. **Blur** is
  the other built-in Redaction.
- **Region** — a rectangle in image pixel coordinates that a
  Redaction applies to.
- **Redactor** — the pluggable callable that performs a Redaction on
  a Frame that is about to leave.
- **Driver** — the low-level seam under an Executor (or Perception):
  the one place a real library (pyautogui, mss) is called, injected
  so tests can substitute a fake and CI needs no display.
- **Launcher** — the injected seam that opens a named app (macOS
  `open -a` in production). Separate from the Driver because
  pyautogui cannot launch apps.
- **Failsafe** — the user's emergency stop: slamming the pointer
  into a screen corner (pyautogui's built-in), surfaced to the Loop
  as an Abort.
- **Abort** — a run halted by the user via the Failsafe or the
  injected abort check. An Abort is not a failure: it is never
  retried, and the Transcript marks it `aborted`, distinct from
  `step_failed` and from a Safety Gate block.
- **Task** — a benchmark unit with a pass/fail outcome and a latency.
- **Benchmark** — the fixed set of Tasks, run the same way every time.
- **Seam** — the public boundary a test observes behaviour through
  (Pocock/tdd vocabulary). Tests live at Seams, never at internals.
- **Tracer bullet** — a ticket that cuts a narrow but complete path
  through every layer and is verifiable on its own (Pocock/to-tickets).
- **Frontier** — tickets whose blockers are all resolved and which can
  start now (Pocock/wayfinder).
- **Fog** — in-scope work that cannot yet be stated as a precise ticket.
