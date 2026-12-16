# Tickets Draft v2 — finer, modular (Pocock `to-tickets`, revised)

DRAFT — pending Ishaan's approval. v2 replaces the 7 coarse tickets
with 25 small ones, grouped by module. Each ticket touches ONE module,
is verifiable on its own at that module's seam, and fits in one fresh
context window. Blocking edges are only genuine gates.

## A. Perception (macOS)

1. **A1 — Permission check script**
   Blocked by: none. Delivers: a script that reports pass/fail for
   Screen Recording + Accessibility on macOS, naming the exact setting
   to change for each failure. Acceptance: on a machine missing a
   permission, output names it; on a granted machine, all green.

2. **A2 — Single-frame capture**
   Blocked by: A1. Delivers: `capture()` returns one real Frame (image
   + digest) via mss, behind the Perception interface. Acceptance:
   test asserts a non-empty frame whose digest matches its image.

3. **A3 — Change detection**
   Blocked by: A2. Delivers: perceptual diff so `capture()` returns
   None when the screen is unchanged, a Frame when it changed.
   Acceptance: static screen = Nones; a window move = one Frame.

4. **A4 — Frame redaction hook**
   Blocked by: A2. Delivers: a pluggable step that can blur/mask
   regions before a Frame ever reaches a model. Acceptance: with a
   mask configured, the masked region differs in the sent Frame and
   is untouched in the local one.

## B. Action (macOS)

5. **B1 — Type + key executor**
   Blocked by: none. Delivers: pyautogui type/key behind the Executor
   interface. Acceptance: text typed into a test window is read back
   exactly by Perception.

6. **B2 — Click + scroll executor**
   Blocked by: B1. Delivers: click/scroll taking coordinates as input
   (grounding supplies them later; none hard-coded). Acceptance:
   click lands on a target control and its state change is verified.

7. **B3 — Open-app action**
   Blocked by: B1. Delivers: open_app launches/focuses a named macOS
   app. Acceptance: Notes opens, comes to front, Frame shows it.

8. **B4 — Failsafe stop**
   Blocked by: B1. Delivers: a corner-slam / hotkey abort that halts
   the Loop mid-Step and marks the run aborted in the Transcript.
   Acceptance: abort during a long type stops further Actions.

## C. Real-desktop loop

9. **C1 — Wire real backends into the Loop**
   Blocked by: A3, B2. Delivers: AgentLoop running with macOS
   Perception + Executor, no other change. Acceptance: the Phase-1
   test suite passes against a stubbed screen, and a scripted real
   run produces a complete Transcript.

10. **C2 — Benchmark Task 1 on a real Mac**
    Blocked by: C1, B3. Delivers: dictate-and-save-note passing on
    real hardware (typed text path), result recorded in the benchmark
    format. Acceptance: 5/5 runs, saved content exact.

## D. Voice

11. **D1 — STT interface + fake provider**
    Blocked by: none. Delivers: the speech-to-text interface and a
    fake that emits scripted Partial Transcripts, so every later
    voice ticket is testable in CI. Acceptance: Loop consumes a fake
    spoken instruction end to end on the virtual backend.

12. **D2 — Mic capture + end-of-speech**
    Blocked by: D1. Delivers: microphone input with silence-based
    end-of-speech detection emitting one final transcript.
    Acceptance: spoken sentence captured, boundaries sane, latency
    from speech-end to transcript logged.

13. **D3 — Real STT provider (Whisper)**
    Blocked by: D1. Delivers: one real provider behind the interface.
    Acceptance: the D2 sentence transcribes correctly; word error
    noted on a fixed 10-sentence test set, published as-is.

14. **D4 — Partial transcript streaming**
    Blocked by: D3. Delivers: partials emitted while speaking, not
    only the final. Acceptance: first partial arrives before
    speech-end on the test set; timing recorded per utterance.

## E. Speculative execution

15. **E1 — Reversible-prefix predictor**
    Blocked by: D4. Delivers: given a Partial Transcript, the set of
    Actions that are predictable AND reversible (e.g. open app,
    focus field) — and nothing else. Acceptance: unit cases include
    the traps: no send/delete/pay is ever in a prefix.

16. **E2 — Speculation runner + cancel**
    Blocked by: E1. Delivers: prefix Actions execute on partials; if
    the finished sentence contradicts them, the run cancels cleanly
    and the Transcript says so. Acceptance: a changed-mind utterance
    ("email Sam — no, Slack him") ends in the right app, no stray
    Actions past the divergence.

17. **E3 — Speculation A/B measurement**
    Blocked by: E2. Delivers: latency with vs without speculation on
    a fixed utterance set. Acceptance: numbers + method in the
    benchmark results, published whichever way they land.

## F. Planner + gateway

18. **F1 — llm-gateway client adapter**
    Blocked by: none. Delivers: the harness calls the gateway's chat
    interface; failures fall back with a clear error, never a hang.
    Acceptance: live smoke against the local gateway, 3/3 replies.

19. **F2 — Model planner**
    Blocked by: F1, C1. Delivers: a Planner that turns an instruction
    + Frame into Steps with expectations, behind the Planner
    interface. Acceptance: Benchmark Tasks 1–3 attempted, each Step
    verified by the existing Loop (no new verify code).

20. **F3 — Stuck-escalation (cascade)**
    Blocked by: F2. Delivers: after 2 failed attempts on a Step, the
    Planner re-asks via the gateway's larger model tier.
    Acceptance: a deliberately ambiguous UI case escalates exactly
    once and the Transcript shows the tier change.

21. **F4 — Repeated-action cache**
    Blocked by: F2. Delivers: identical (app, intent, screen-state)
    Steps reuse a prior verified Action sequence. Acceptance: second
    run of Task 1 uses the cache and its latency drops; a changed
    screen invalidates it.

## G. Safety + transcript

22. **G1 — Transcript file + replay view**
    Blocked by: C1. Delivers: runs write a Transcript file; a simple
    reader prints it step by step with Frames referenced.
    Acceptance: a completed run replays fully from its file alone.

23. **G2 — Voice confirmation at Safety Gates**
    Blocked by: D2, G1. Delivers: at an Irreversible Action the
    harness speaks/writes what it is about to do and proceeds only on
    a spoken or typed yes. Acceptance: "no" and silence both block;
    the decision is in the Transcript.

## H. Benchmark + accessibility

24. **H1 — Task runner for all 10 Tasks**
    Blocked by: F3, E3, G2. Delivers: one command runs the full
    Benchmark, writing pass/fail + latency per Task in the published
    format. Acceptance: a full run completes unattended except at
    Safety Gates.

25. **H2 — README results + accessibility validation**
    Blocked by: H1. Delivers: Benchmark results published in the
    README with method, failures included; then the fully hands-free
    scenario run as a real user flow, with every point that still
    needed a keyboard/mouse filed as its own bug ticket.
    Acceptance: README numbers match the results file exactly.

---
Frontier now (nothing blocked): A1, B1, D1, F1 — four parallel starts.
Critical path: A1→A2→A3→C1→F2→F3→H1→H2, with D and E chains joining
at E3/G2.
