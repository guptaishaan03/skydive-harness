# skydive-harness

![A hand-sketched scene: you speak, the screen's private parts stay covered, and a shield checks everything before it sends](docs/assets/sketch-hero.svg)

**Talk to your computer. It does the task — and checks its own work
after every step.**

skydive-harness is a voice-first desktop agent built as a *harness*,
not a model bet. Models keep changing; what makes an agent safe and
useful is the layer around the model — eyes that respect privacy,
hands that refuse dangerous moves, and a habit of verifying every
action. That layer is what's being built here, one small,
independently reviewed ticket at a time.

Inspired by OpenAI's SkyDive demos (voice-driven computer use that
starts acting mid-sentence). The real use case is accessibility:
driving a computer by voice, for people a keyboard and mouse don't
work well for.

## How it works

![A hand-sketched loop: listen, see, act, verify — with a red safety gate where send, delete and pay wait for your yes](docs/assets/sketch-loop.svg)

- **Listen** — streaming speech-to-text; the harness starts on the
  predictable, reversible part of a sentence before you finish it.
  *(Planned: D/E modules.)*
- **See** — screenshots only when the screen actually changes, and
  private regions are masked or blurred before any frame reaches a
  model. *(Built: A module.)*
- **Act** — type, key, click, scroll, grounded by a vision model,
  never hard-coded coordinates. *(Type + key built: B1.)*
- **Verify** — a fresh look after every action; on mismatch, retry
  (max 3), then stop and report instead of guessing.
- **Safety gate** — send, delete, pay and submit always stop and ask.
  Every run leaves a full transcript.

## Status — what's actually built

98 tests, CI green, everything below closed as a GitHub issue with a
two-reviewer validation gate (code quality + spec fit) before closing.

| Module | State |
|---|---|
| Phase 1 loop (virtual desktop) | ✅ Built — benchmark task passes 5/5; a deliberately dropped action is caught by verify and passes on retry |
| A · Perception (macOS) | ✅ A1 permission check · A2 frame capture · A3 change detection · A4 redaction (mask/blur) |
| B · Action | 🔨 B1 type + key, B2 click + scroll, B3 open-app and B4 failsafe stop built — Module B (the hands) is complete: injected seams, refusals before any driver call, abort distinct from failure |
| C · Real-desktop wiring | 🔨 C1 loop wiring built (Loop runs MacPerception + MacExecutor against a stubbed screen; scripted run entry ready). C2 first task on a real Mac next |
| D · Voice | ⏳ STT interface, microphone, Whisper, partial streaming |
| E · Speculation | ⏳ Reversible-prefix prediction + measured A/B |
| F · Routing | ⏳ llm-gateway adapter, model planner, escalation, cache |
| G · Trust | ⏳ Transcript files + replay, voice confirmation at gates |
| H · Proof | ⏳ All 10 benchmark tasks, published results, accessibility run |

**Honest limits, stated plainly:** the macOS pieces (A, B1) are
verified through injected fakes in CI on Linux — real typing into a
real Mac window, and real permission prompts, get their hardware
check in C2. pyautogui typing is ASCII-only for now; that's written
down in the code, not discovered later. The Phase-1 latency numbers
are from a virtual desktop and are *not* real-world numbers.

## Benchmark

A fixed set of 10 desktop tasks (dictate-and-save a note, compose an
email that stops at the Send gate, play 2048 by voice, a fully
hands-free accessibility scenario, and six more in
[PLAN.md](PLAN.md)), scored pass/fail with per-task latency and
published here when H lands — including the failures.

Phase-1 result so far (virtual backend, Dec 16, 2026): **5/5 runs
pass**; the fault-injected run passes on attempt 2.
Method and raw results: [benchmarks/results/phase1.json](benchmarks/results/phase1.json).

## The build method

Scope and tickets follow Matt Pocock's skills (vendored in
[`skills/`](skills/), MIT): `to-spec` → [SCOPE.md](SCOPE.md),
`domain-modeling` → [GLOSSARY.md](GLOSSARY.md), `wayfinder` →
[docs/WAYFINDER.md](docs/WAYFINDER.md), `to-tickets` → 25
module-sized issues, `tdd` for every ticket, and `code-review`
(two independent axes — Standards and Spec) as the gate before any
issue closes. That gate has already caught real bugs in shipped
code; the fixes are in the issue history.

Start with [PLAN.md](PLAN.md) for the full plan, or the issues tab
for the live frontier.
