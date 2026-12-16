# Scope — skydive-harness

Written with Matt Pocock's skills (vendored in `skills/`, MIT, source:
github.com/mattpocock/skills @ 0cf239c, Dec 16 2026): synthesised with
`to-spec`, language sharpened with `domain-modeling` (see GLOSSARY.md),
route charted with `wayfinder` (docs/WAYFINDER.md), work sliced with
`to-tickets` (draft in docs/TICKETS-DRAFT.md, pending approval).

## Problem Statement

People who find a keyboard or mouse difficult — and, secondarily,
anyone whose hands are busy — cannot use most desktop software at the
speed of speech. Existing computer-use agents are closed, tied to one
model and one app, stream the whole screen to one vendor, and give the
user no auditable record of what was done in their name. There is no
open, model-agnostic harness a person can run, inspect, and trust with
real tasks.

## Solution

A voice-first desktop Harness the user runs themselves: it perceives
the screen change-by-change, acts through grounded Actions, Verifies
every Step before moving on, pauses at Safety Gates before anything
irreversible, and writes a Transcript for every run. The Model is
swappable and routed through the user's own llm-gateway, so cost,
privacy, and model choice stay with the user.

## User Stories

1. As a user with limited keyboard/mouse use, I want to open an app by
   voice, so that I can start work without a pointer.
2. As a hands-free user, I want to dictate a note and have it saved, so
   that I can capture thoughts end to end by voice alone.
3. As a hands-free user, I want the harness to start on my partial
   sentence, so that common tasks feel instant, not dictation-slow.
4. As a user, I want every Step verified on screen, so that a missed
   click is retried, not silently compounded.
5. As a user, I want the harness to stop and ask before sending,
   deleting, paying, or submitting, so that nothing irreversible
   happens without my say-so.
6. As a user, I want a full Transcript of a run, so that I can defend
   or undo what was done, line by line.
7. As a user, I want to swap the Model without changing the Harness,
   so that I am not locked to one vendor.
8. As a cost-conscious user, I want routine Steps routed to a small
   fast model and hard Steps escalated, so that a task costs cents.
9. As a repeat user, I want repeated Actions cached, so that my daily
   tasks get faster over time.
10. As a user, I want to compose an email by voice and review it at
    the Send gate, so that email is hands-free up to the one decision
    that matters.
11. As a user, I want to fill a form from spoken fields, so that
    admin work is accessible to me.
12. As a user, I want to navigate an app by voice only, so that I am
    never stranded mid-task needing a mouse.
13. As a user, I want to play a simple game by spoken moves, so that
    the system proves low-latency control, not just form-filling.
14. As a user, I want to copy information between apps by voice, so
    that multi-app work is not a clipboard-and-pointer exercise.
15. As a user, I want to find and toggle a setting by voice, so that
    configuring my own machine does not need assistance.
16. As a user, I want a spoken web search read back to me, so that
    looking something up is a closed voice loop.
17. As a user, I want to rename or move a file by voice, so that file
    management is accessible.
18. As a developer evaluating this project, I want a fixed Benchmark
    with honest pass/fail and latency, so that I can judge it by
    numbers, not a demo video.
19. As a developer, I want the loop testable without a display, so
    that CI can prove behaviour at the Seam, not on someone's laptop.
20. As a user on a new machine, I want a permission check that tells
    me exactly which OS permissions to grant, so that setup is not
    trial and error.

## Implementation Decisions

- One Seam for tests: the Agent Loop's public run interface, observed
  through Frames and Transcripts (per `tdd`: test behaviour at
  pre-agreed Seams, never internals). Phase 1 already tests there.
- Backends behind interfaces: Perception, Executor, Planner, and STT
  are each swappable; the virtual backend (built) and the macOS
  backend (next) implement the same surface.
- macOS first; Windows/Linux are later efforts, not this scope.
- Routing only through llm-gateway: cascade + semantic cache live
  there, not reimplemented here.
- Speculative Execution only on the reversible prefix of a Partial
  Transcript; Safety Gates are never speculated past.
- Retry is bounded (3 attempts per Step), then the run stops and
  reports. No silent thrashing, no unverified success claims.
- Transcripts are local files by default; nothing leaves the machine
  except Model calls the user configured.
- Benchmark is fixed before features widen: the 10 Tasks in PLAN.md
  are the acceptance yardstick for every later phase.

## Testing Decisions

- Good test = behaviour through the Loop Seam: given a Task, assert
  the verified outcome and the Transcript, not internal calls.
- Prior art: Phase-1 tests (loop pass, dropped-Action retry,
  change-triggered capture, gate default-deny, transcript shape).
- Every new backend gets the same Task suite run against it; a
  backend passes when the suite passes, not when it demos well.
- Benchmark runs are the release gate: publish pass/fail + latency
  with the method, failures included (project ideology).

## Out of Scope

- Training or fine-tuning a model.
- A hosted/cloud version; this is a local, user-run harness.
- Windows/Linux backends (later efforts if macOS adoption is real).
- Mobile control.
- Acting past a Safety Gate without a human, ever.
- Bypassing OS permissions, CAPTCHAs, or app security controls.

## Further Notes

- Adoption bar (project ideology): a real hands-free user completing
  real Tasks. The accessibility Task (#10 in PLAN.md) is not a
  stretch goal; it is the point.
- Alternatives to Pocock's skills considered: Spec Kit, BMAD, and GSD
  own the whole process and are heavier; Pocock's are small,
  composable, and keep control with the developer — which is why they
  fit this repo. They are vendored, so they can be adapted, not obeyed
  blindly.
