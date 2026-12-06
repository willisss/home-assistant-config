# Session log: Step 6a retired without promotion

**AI-WRITE-SYNC:** `myrtle-compass-ember-6640`
**Observed predecessor marker:** `copper-kookaburra-vista-2048` (commit `2e3ac15`)

**When:** 2026-08-01 AEST
**Scope:** documentation only. **No live decision, actuator, helper, template,
entity or work-mode path changed.** v3 remains the live replacement-price source;
Brain4 `Self Use`, armed, sole work-mode writer.

## Decision

**Step 6a is RETIRED without promotion**, on Rich's call. Full rationale:
`docs/brain_v4/step6a-retirement-decision-20260801.md`.

The analysis was sound; the economics were not. Median replacement-price delta
**+0.0003/kWh**, balanced in both directions, affecting a sell path that has
**never executed a trade** in the system's history. Six external review rounds,
of which the last four concerned the guards around the change rather than the
change itself — and a circular dependency (proof-of-consumers demanded before
the cutover that creates the consumers) had no exit that did not involve either
deploying or stopping.

Stopping is the cheaper correct answer. Nothing regresses: the live path is
exactly what has been running safely all along.

## What was written

* `step6a-retirement-decision-20260801.md` — decision, evidence, what is kept vs
  retired, the deliberate retirement procedure, and the lessons banked.
* `CURRENT_STATE.md` §8.7 retitled **RETIRED**, with the surviving hazard
  promoted to the top of the section; open items rewritten (Step 6b is no longer
  gated on 6a; the bridge horizon is flagged open; self-fund named as next work).
* `START_HERE.md` state table and shadow inventory marked retired, and the
  retirement doc inserted at position 11 in the reading order — **ahead of** the
  Step 6a design and all six reviews, so nobody picks up a closed project
  believing it is pending.
* Retirement doc added to the documentation-audit parity set so the two trees
  cannot silently diverge on it.

## The finding that outlives the project

`hours_until_refill` answers *"when does cheap energy START"*. The bridge asks
*"how long must the battery carry the house, and how much reserve must be
restored"*. Reusing one as the other, at 2026-07-17 13:01: horizon 24 h → 0 h,
bridge required 79.5 → 1.5 kWh, `SHORT` → `SURPLUS`, cancelling a real recovery
Force Charge at 50% SoC.

> **Arrival at a cheap interval is the start of replenishment, not proof that
> replenishment is complete.**

Kept as a permanent fixture in `test_brain4_replacement_engine.py` and quoted in
both canonical docs. This is the highest-value output of the exercise and it is
independent of Step 6a shipping.

## Also kept

`brain4_scope_audit.py` (recursive, cycle-safe, root-confined, fail-closed
include-graph discovery) + 21 adversarial tests; `brain4_regression.py`; the
expanded documentation audit; the repaired and proven backup path; and
`docs/AI_WRITE_SYNC_PROTOCOL.md`, now exercised across ten transactions with
unbroken marker continuity.

## NOT done — deliberate

**Entity retirement is not executed in this transaction.** The two shadow
packages still exist and still run. Removing them means deleting YAML entities,
which on this system leaves **restored registry ghosts** — the v1/v2 fossil
purge left 49 orphaned entities and the lesson was expensive. The procedure is
written up (retirement doc §4.1) and should be run as its own careful pass with
a fresh backup, not bundled into a documentation commit at the end of a long
session.

Consequence until then: two inert sensors and one 300 s recorder poll continue.
Zero decision impact — both publish `feeds_decision: false` and the scope audit
enforces that nothing consumes them.

## Validation

```
[PASS] engine + surface tests           139 passed, 0 failed
[PASS] scope audit (live config)        PASS
[PASS] scope audit fault tests          21 passed, 0 failed
[PASS] documentation audit              PASS
ALL STAGES PASSED
```

Canonical/mirror md5 parity confirmed for all three edited documents.

## Next

Self-fund sell economics. Rich's original question — *can spare capacity pay for
the day?* — remains unanswered and is blocked on something simpler than Step 6a:
the shadow computes **gross** export revenue, subtracting no tranche cost,
round-trip loss, friction or replacement policy.
