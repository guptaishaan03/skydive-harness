# Tickets Draft — tracer bullets (Pocock `to-tickets`)

DRAFT — pending Ishaan's approval of granularity and blocking edges.
On approval these publish as GitHub issues labelled ready-for-agent,
in dependency order. Each is a vertical slice: demoable on its own,
sized for one fresh context window.

1. **T1 — macOS perception backend**
   Blocked by: none.
   Delivers: change-triggered Frames from a real Mac screen (mss +
   perceptual diff) behind the existing Perception interface, plus a
   permission-check script that names the exact macOS permissions
   needed. The Phase-1 Task suite runs against it.

2. **T2 — macOS action backend + first real Task**
   Blocked by: T1.
   Delivers: pyautogui click/type/key/scroll behind the Executor
   interface; Benchmark Task 1 (dictate-and-save a note) passing on a
   real Mac, Transcript produced.

3. **T3 — Streaming voice in**
   Blocked by: none (interface work), demo needs T2.
   Delivers: STT behind a swappable interface emitting Partial
   Transcripts; a spoken instruction drives the Loop end to end on
   the virtual backend, latency measured.

4. **T4 — Speculative execution**
   Blocked by: T3.
   Delivers: the reversible prefix of a Partial Transcript starts
   before the sentence ends; measured time saved vs wait-for-full,
   published either way.

5. **T5 — Model planner via llm-gateway**
   Blocked by: T2.
   Delivers: a Model Planner behind the Planner interface, routed
   through llm-gateway (small model routine, big model when stuck);
   Benchmark Tasks 1–3 attempted by the model, pass/fail recorded.

6. **T6 — Full Benchmark run + README numbers**
   Blocked by: T4, T5.
   Delivers: all 10 Tasks run, results + method published in the
   README, failures included.

7. **T7 — Accessibility validation**
   Blocked by: T6.
   Delivers: the fully hands-free scenario run as a real user flow;
   every point where a keyboard/mouse was still needed is filed as a
   bug ticket, not hidden.
