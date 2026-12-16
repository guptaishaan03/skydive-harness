# Build Plan — Skydive-style Desktop Harness

Date: Dec 16, 2026. Status: plan for Ishaan's approval — no full-system code yet.

## What this is, in one line
A model-agnostic, voice-first desktop harness: it sees the screen, hears
partial speech, acts through click/type/key/scroll, verifies every step,
and pauses before anything irreversible. The model is swappable — the
harness is the product. This is harness engineering, not a model bet.

Why it matters: accessibility first. Voice control for people who find
keyboard/mouse difficult is the real use case, not a demo trick.

## Name
Proposed: `skydive-harness` (repo: github.com/guptaishaan03/skydive-harness)
Alternative: `desktop-harness`. Confirm before push.

## Stack — choices with reasons
- Language: Python 3.12 — matches llm-gateway, fastest to ship, best
  ecosystem for screen/automation on macOS + Linux.
- Screen capture: mss (fast, cross-platform) + perceptual diff —
  capture only on change, not constant full frames. Cuts cost/latency.
- Grounding / action: pyautogui for click/type/key/scroll, with
  coordinates coming from the vision model, never hard-coded.
  macOS target first (where SkyDive lives); Linux dev/test here.
- Voice: streaming STT interface behind a provider swap point —
  start with Whisper (local/API) behind an interface; partial
  transcripts are first-class events, not an afterthought.
- Model routing: through the existing llm-gateway — cascade: small
  fast model for routine UI steps, large model only when stuck;
  semantic cache for repeated UI actions. Gateway stays the single
  routing/cost point.
- Verify loop: screenshot after every action, diff against expected
  state described before the action; on mismatch, re-plan (max 3
  retries, then stop and report — never thrash).
- Safety: allow-list of reversible actions runs freely; irreversible
  actions (Send, Delete, Pay, Submit) pause for explicit user OK.
  Every run writes a full transcript: instruction, screenshots,
  actions, verification results — defensible line by line.
- Speculative execution: on a partial transcript, begin only the
  predictable, reversible prefix (e.g. open Gmail, hit Compose on
  "send an email to..."). Never speculate past a safety gate.

## Phases
1. **Perception–action–verify loop, one task end to end.** ✅ Built
   Dec 16, 2026 on the virtual desktop backend (5/5 benchmark runs,
   fault-injected retry proven, 6 tests). Real-desktop backend
   (mss + pyautogui on macOS) is the next step inside this phase.
   Dictate-and-send is too risky as task #1 — use: open a notes/text
   app by voice, dictate a sentence, verify it landed, save.
   Done when: loop passes 5/5 runs, transcript produced, no model
   hard-coded (config-swappable).
2. **Voice + speculative execution.** Streaming STT, partial-
   transcript triggers, measure latency saved vs wait-for-full-sentence.
3. **Safety gates + transcript.** Irreversible-action pause, full
   audit log, failure cases: wrong window, popup, changed UI.
4. **Gateway routing + cache.** Cascade via llm-gateway, repeated-
   action cache, publish cost/latency delta vs single-big-model.
5. **Benchmark + README numbers.** Fixed 10-task set (below), run,
   publish pass/fail + latency honestly — including failures.
6. **Accessibility pass.** One fully hands-free scenario start to
   finish, tested as a real user flow, not a checklist.

## Benchmark — fixed from day one (~10 tasks)
1. Open app by voice, dictate + save a note
2. Dictate-and-compose an email (stop at Send gate)
3. Fill a web form from spoken fields
4. Navigate an app by voice only (no keyboard/mouse)
5. Play 2048 / a simple game by spoken moves (10 moves)
6. Copy info from one app into another
7. Find a setting and toggle it
8. Search the web and read back the top result title
9. Rename/move a file by voice
10. **Accessibility: fully hands-free completion of tasks 1+3**
Scoring: pass/fail per task, per-task latency (speech-start to
verified-done), retries, and safety-gate hits. Publish the method
with the numbers. No number without its method.

## Risks — named up front
- Grounding errors: vision model clicks the wrong element.
  Mitigation: verify-every-step + retry cap + transcript.
- Latency: screenshot+model per step is slow. Mitigation: change-
  triggered capture, small-model cascade, action cache.
- OS permissions: macOS accessibility/screen-recording permissions
  gate everything. Mitigation: Phase 1 includes a permission check
  script and clear setup doc — this is the adoption blocker.
- Voice in noise / partial-transcript mistakes. Mitigation:
  speculation only on reversible prefix, confirm at gates.
- Platform scope creep: Windows/Linux parity later; macOS first.

## Ideology (standing rule for all Ishaan's projects)
Own it end to end. Adoption is the bar — a person with limited
keyboard/mouse use actually completing tasks is adoption, not views.
Self-teach the unfamiliar parts (accessibility APIs, STT streaming).
Prove value with honest measured numbers. Operate a level above.
