# Wayfinder Map — skydive-harness

Local-markdown tracker form of Pocock's `wayfinder` map (no tracker
configured yet; graduates to GitHub issues on request).

## Destination

A macOS user completes the full 10-Task Benchmark hands-free, with
every Step verified, every irreversible Action gated, and the results
published honestly in the README.

## Notes

- Vocabulary: GLOSSARY.md. Method: skills/ (Pocock, MIT).
- Standing rule: project-building ideology — adoption is the bar,
  honest measured numbers, own it end to end.
- One decision per session; research tickets may run in parallel.

## Decisions so far

- Phase 1 loop seam: tests observe the Loop's public run interface —
  proven, 6 tests, CI green (Dec 16, 2026).
- Backend strategy: virtual backend first to prove the loop, macOS
  backend next behind the same interfaces (Dec 16, 2026).
- Name and repo: skydive-harness, public, github.com/guptaishaan03
  (Dec 16, 2026).

## Frontier (specifiable now, unblocked)

All 25 tickets published as GitHub issues #1–#25 (Dec 16, 2026),
labelled ready-for-agent. Worked one at a time, TDD + validation
after each. Modules A (A1-A4) and B (B1-B4) are complete and C1 is DONE (Dec 16, 2026) — each ticket behind the two-axis code-review gate; A1 also fixed after retroactive validation. Frontier now: C2 (needs the users Mac), D2, F1. D1 is DONE.

## Not yet specified (fog)

- Which STT provider wins on latency vs accuracy for Partial
  Transcripts — sharpens after T3 measures the local option.
- Grounding quality of the gateway's current models on real macOS
  UI — cannot be ticketed until T2 produces real Frames.
- Whether speculative execution actually saves user-perceived time —
  needs T4's measurement before any optimisation ticket exists.

## Out of scope

- Windows/Linux backends, mobile, hosted version, model training —
  see SCOPE.md. These never graduate from here; they would be fresh
  efforts with a redrawn destination.
