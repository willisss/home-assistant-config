# Session log: Step 6a — recursive fail-closed include discovery

**AI-WRITE-SYNC:** `ironbark-solstice-marlin-7702`
**Observed predecessor marker:** `copper-kookaburra-vista-2048` (commit `2e3ac15`,
`docs/brain_v4/step6a-final-promotion-review-20260801.md`)

**When:** 2026-08-01 AEST
**Scope:** scope audit + its fault tests. **No live decision, actuator, helper,
template or work-mode path changed.** v3 remains the only replacement price
feeding control; Brain4 `Self Use`, sole work-mode writer.

## Review outcome: FAIL — and my "ready to go" answer was wrong

The 2026-08-01 final promotion review returned **FAIL**. It is correct, and it
corrects me: asked the day before whether we were ready, I answered "technically
yes, with caveats". With a synthetic proof and a false-passing scope audit, the
honest answer was no.

## Addressed this transaction — gate item 1 of 5

**P1 recursive-include false-pass. FIXED.** Reproduced first: a fragment two
levels down (`configuration.yaml` → `review_parent.yaml` →
`fragments/x.yaml`) carrying a live `sensor.brain4_replacement_v4_shadow`
reference produced `PASS`. Discovery followed includes from the root file only.

Discovery is now a worklist over the whole include graph, with:
* **recursion** into includes declared inside included files;
* **cycle detection** — `a → b → a` terminates immediately (verified 0 s);
* **root confinement** — `!include ../outside.yaml` is refused;
* **fail-closed on unresolvable targets** — a declared active surface that
  cannot be inspected blocks, because unverifiable must never read as fine.

**The over-permissive test was flipped.** `missing include target does not crash`
expected exit 0; an unverifiable active surface must block a promotion
invariant. Now `attack 12`, expecting failure.

Committed regressions added: nested 2-level include, include cycle, root escape.
**18 → 21 cases, all passing.**

## A harness bug the new strictness exposed

Making the audit fail closed broke three controls. Cause was the harness, not
the audit: it copied the REAL `configuration.yaml`, whose many include targets
are absent from the temporary tree, so every control hit the new
unresolvable-include failure. Fixed by writing a minimal self-consistent
`configuration.yaml` in the test tree. The strictness is the feature; the test
fixture had to become honest about what it builds.

## NOT addressed — gate items 2-5 remain

* **the money-path cutover is still not implemented** (P0) — both files unchanged;
* **the rendered proof is still synthetic** (P1) — the reviewer is right that my
  five "fault cases" differ only in a `reason` field that is never consumed, and
  that `risk_gated = "gate_ok" in econ` tests the whole economics file rather
  than the risk-sensor definition. It must render the actual candidate templates;
* **the proof's execution context is non-deterministic** (P1) — `0 passed, 19
  failed` with 401s inside the Core container versus `15/4` from the SSH addon;
* live parity/traces/rollback re-checks at promotion time.

Operating instruction unchanged: **keep v3 live, keep Step 6a isolated, do not
promote.**

## Validation

```
[PASS] engine + surface tests           139 passed, 0 failed
[PASS] scope audit (live config)        PASS: Step 6a scope invariant holds
[PASS] scope audit fault tests          21 passed, 0 failed
[PASS] documentation audit              PASS
ALL STAGES PASSED
```
