# Session log: Step 6a — scope-audit false passes fixed, cutover contract made fail-closed

**AI-WRITE-SYNC:** `basalt-riverstone-ember-4471`
**Observed predecessor marker:** `ochre-cassowary-tide-7318` (commit `7dc8d40`,
`docs/brain_v4/step6a-pricing-only-scope-contract-re-review-20260731.md`)

**When:** 2026-07-31 18:08 AEST
**Scope:** guard scripts, tests, docs. **No live Brain4 decision, actuator,
helper or work-mode path changed.** v3 remains the only replacement price
feeding control; Brain4 stayed `Self Use` and sole work-mode writer.

Markers observed and declared **before** the first repository edit.

---

## Review outcome

`FAIL` for closing the pricing-only promotion blockers. Inert shadow remains
safe; whole-path Step 6a remains `NO-GO`. Both P1s reproduced before acceptance.

## P1 — the scope audit false-passed the regression it names. FIXED.

**This is the third time a guard I wrote has been weaker than it read.** The
progression is worth recording because the failure mode repeated in a new
costume each time:

1. **v1** — asserted a Python symbol was absent, read zero YAML.
2. **v2** — read YAML, but false-passed three real attacks.
3. **v3** (this) — fail-closed, observed counts, adversarially tested.

The three v2 false passes, all reproduced:

* **Optional `unique_id` removed.** `sensor_blocks()` discovered consumers only
  by `unique_id`. HA does not require one. Deleting that single line made an
  active, repointed bridge template invisible, and the audit printed `PASS`.
* **`scripts.yaml` never scanned.** Active via `configuration.yaml`, outside the
  hardcoded `packages/*.yaml` + `automations.yaml` pair.
* **Empty config root → `PASS`.** "0 active config files inspected" followed by
  `PASS`. Reproduced exactly:
  ```
  Brain4 Step 6a scope audit — 0 active config files inspected
    2 direct horizon consumers still on sensor.brain4_hours_until_refill: OK
  PASS: Step 6a scope invariant holds     exit=0
  ```

**And the worst part, which the review named precisely:** that "2 direct horizon
consumers ... OK" line was `len(DIRECT_HORIZON_CONSUMERS)` — the length of a
tuple **in the audit's own source**. It could never print any other number. It
read as verification while verifying nothing. Same class as the 2026-07-17 lying
reason string and the `float(0)` plausible defaults: **a diagnostic that cannot
report failure.**

### What v3 does differently

* **Fails closed** on missing config root, missing package dir, no package files,
  or a missing required file. "I could not look" is never "it is fine".
* **Requires expected consumers to be FOUND.** Absence is a failure, not a
  silent skip — that was the exact mechanism of attack 1.
* **Prints only observed counts.** Live now reports `references: 7`,
  `direct horizon consumers verified: 2 of 2`, `bridge-chain verified: 3 of 3`.
  Every number is measured.
* **Matches by `unique_id` OR friendly `name:`**, plus a whole-file reference
  floor (`>= 7` in `brain4_shadow.yaml`), so a partial repoint is caught even if
  block parsing fails.
* **Discovers surfaces from `configuration.yaml` includes** plus a fail-closed
  base list (`automations/scripts/scenes/templates`). Surfaces inspected went
  **29 → 60**.

### Committed adversarial tests

`config/scripts/test_brain4_scope_audit.py` — 13 cases building temporary config
trees: the reviewer's three attacks, partial repoint, bridge consumer reading a
Step 6a entity, candidate reading the bridge horizon, unrelated package leak,
expected consumer deleted, nonexistent root, missing package dir, plus two
controls (unmodified config passes; comments naming the forbidden entities do not
trip it). **13 passed, 0 failed.**

### One regression entry point

`config/scripts/brain4_regression.py` runs engine+surface tests, the live scope
audit, the scope fault tests and the documentation audit, failing if any stage
fails. The review's point stands: a guard that is not in a normal regression run
is a claim about a past session, not a defence.

## P1 — cutover contract inconsistent and not fail-closed. FIXED.

The contradiction was real: §8.1 "the one file that changes", §8.2 "no consumer
changes", §8.3 requiring fail-safe wiring in a second file.

**The deeper defect matters more.** I claimed preserving the entity_id meant no
consumer changes were needed. Verified false:

```
stale forecast -> price = 0.1, coverage_ok = False, reason = forecast_stale
```

The candidate publishes its numeric price **whenever a price exists, even with
the gate shut**, and every current consumer reads only that state. Preserving the
entity_id preserves nothing safety-relevant — a stale or overlap-conflicted price
would flow into the sell gate exactly like a good one. **My "no consumer
changes" line was not merely wrong, it was the dangerous half of the contract.**

§8 rewritten as an exact **two-file, three-consumer** fail-closed diff:

* `brain4_economics.yaml` — replace the producer (eight-input trigger list in
  **current** HA syntax, `triggers:` / `trigger: state`) **and** gate
  `brain4_replacement_risk_acceptable` on `gate is boolean and gate`, so a
  missing attribute (`None`), an unavailable entity (`None`) or a truthy string
  `"False"` all take the conservative path;
* `brain4_shadow.yaml` — gate replacement/sell, `arb_buy_ok`, `ev_protect` and
  sell eligibility identically in **both** twins;
* acceptance now requires **rendered** fault-path proofs of the actual decision,
  reason and replacement-risk entity under stale forecast, stale price, invalid
  helper, coverage gap and overlap conflict — pure-engine tests cannot prove a
  rendered decision is safe.

## P2 — stale documentation. FIXED.

§10 still called the widened bridge replay "not run — the blocking item"; it has
been run repeatedly and the blocker is a known counterexample, not missing
evidence. The deployed candidate header still said 71 tests (now 139).

## Validation

```
[PASS] engine + surface tests           139 passed, 0 failed
[PASS] scope audit (live config)        PASS: Step 6a scope invariant holds
[PASS] scope audit fault tests          13 passed, 0 failed
[PASS] documentation audit              PASS
ALL STAGES PASSED
```

Plus `check_config` valid; canonical/mirror design doc md5 **MATCH**; live at
close `sensor.brain4_decision` `Self Use`, `select.fox_work_mode` `Self Use`,
v3 replacement **0.1814 still feeding control**, v4 shadow 0.1833 inert.

## Status

Step 6a: **shadow, pricing-only**, promotion still withheld pending re-review of
these fixes and explicit approval. Whole-path remains `NO-GO` — the bridge still
needs its own survival/recovery horizon replayed against all 27 recorded
`BRIDGE_SHORT` samples. Not attempted.

Step 6b unchanged, gated on 6a and its own unmet soak.
