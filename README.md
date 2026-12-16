# skydive-harness

A model-agnostic, voice-first desktop harness — perception, action
tools, context, and a verify-every-step loop around a swappable model.

Inspired by OpenAI's SkyDive demos (voice-driven computer use that
starts acting on partial sentences). The bet here is different: the
model underneath will keep changing, so **the harness is the product**
— harness engineering: the layer that gives a model tools, context,
safety gates, and the ability to take real action.

## Why
Accessibility first: voice control for people who find a keyboard or
mouse difficult. Everything else is a demo of that.

## How it works (planned)
- **Perception:** change-triggered screenshots, not constant frames
- **Action:** click / type / key / scroll, grounded by a vision model
- **Verify:** screenshot after every action; adjust on mismatch
- **Voice:** streaming speech-to-text + speculative execution on the
  predictable, reversible prefix of a partial instruction
- **Safety:** pause before irreversible actions (Send, Delete, Pay);
  a full transcript for every run
- **Speed:** routed through llm-gateway — small model for routine UI
  steps, big model only when stuck, cache for repeated actions

## Benchmark
A fixed 10-task desktop benchmark, scored pass/fail with per-task
latency, published honestly in this README once Phase 5 lands.
See PLAN.md for the task list and the full build plan.

## Status
Phase 1 built — see [PLAN.md](PLAN.md).

**Measured (virtual desktop backend, Dec 16, 2026):** the Phase-1 task
(dictate-and-save a note) passes **5/5 runs**; a fault-injected run
where the first type action is dropped is caught by verification and
passes on retry (2 attempts). 6 tests pass. Method and full results:
[benchmarks/results/phase1.json](benchmarks/results/phase1.json).

Honest limit: these numbers prove the loop — perception, action,
verify, retry, safety gate, transcript — not real-desktop grounding.
Real numbers come when the mss/pyautogui backends run on a Mac.

## Method
Scope and tickets follow Matt Pocock's skills (vendored in `skills/`, MIT): `to-spec` for SCOPE.md, `domain-modeling` for GLOSSARY.md, `wayfinder` for the route, `to-tickets` for tracer-bullet slices, `tdd` for testing at the loop seam.
