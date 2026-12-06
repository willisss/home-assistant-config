# Brain4 Step 6a Pricing-only Scope/Contract Re-review

**Reviewed:** 2026-07-31 17:57 AEST
**Reviewed commit:** `557f9db5d6fd10bcea606f4101a8eb6d85edf66c`
**Observed predecessor AI-WRITE-SYNC:** `jarrah-tempest-quill-2073`
**AI-WRITE-SYNC:** `ochre-cassowary-tide-7318`
**Decision:** `FAIL` for closing the pricing-only promotion blockers. The
current inert shadow remains safe and healthy. Whole-path Step 6a remains
`NO-GO`.

## Executive decision

Do not promote Step 6a from shadow.

Commit `557f9db` correctly fixes the Python reference's current-price
unavailability handling. The reference now agrees with the Jinja candidate's
fail-closed behaviour, all 139 engine/surface tests pass, the live candidate is
healthy and isolated, and v3 remains the only replacement price feeding
control.

The response does not close the two P1 promotion blockers:

1. the new configuration-aware scope audit reports `PASS` for concrete active
   configurations that violate the invariant it claims to defend; and
2. the cutover contract says only one file and no consumers change, while its
   required coverage fail-safe necessarily changes a second file and three
   consumer surfaces.

This is not a live incident. The defects are in the guard and proposed promotion
contract. No Step 6a output feeds a decision or actuator today.

## Scope

- complete diff from `ae2fabb` to `557f9db`;
- the new scope audit and adversarial temporary-config mutations;
- Python surface current-price behaviour and all 139 tests;
- the revised cutover contract and every current v3 consumer;
- full-July Recorder replay;
- source/live hashes, configuration, repairs, logs, entity states and the
  latest Brain4 apply trace;
- documentation parity and audit coverage.

No controller, automation, helper, selector, dashboard, integration, decision
or actuator was changed during this review.

## Findings

### P1 — the scope audit can false-pass the regression it names

`brain4_scope_audit.py` is a material improvement over the earlier pure-engine
symbol assertion, but it is not yet a trustworthy permanent guard.

Three adversarial tests against temporary configuration copies returned exit 0:

#### 1. Direct bridge consumer escaped the parser

The `unique_id` line was removed from the still-active “Brain4 Bridge Required
kWh” template and all six of its
`sensor.brain4_hours_until_refill` references were repointed to
`sensor.future_bridge_recovery_horizon`.

The audit still printed:

```text
2 direct horizon consumers still on sensor.brain4_hours_until_refill: OK
PASS: Step 6a scope invariant holds
```

Home Assistant does not require a template sensor to have a `unique_id`.
The audit's `sensor_blocks()` discovers consumers only from `unique_id`, never
asserts that the expected consumers were found, and prints the configured tuple
length rather than a verified match count. A missing/renamed/omitted identifier
therefore converts a dangerous configuration into a false `PASS`.

#### 2. Active `scripts.yaml` consumer was invisible

A valid script referencing
`sensor.brain4_replacement_v4_shadow` was added to a temporary `scripts.yaml`.
That file is active through `configuration.yaml` but is not scanned; the audit
only reads `packages/*.yaml` and `automations.yaml`. It again returned `PASS`.

The current repository-wide and live searches find no such consumer, so this is
a guard-coverage defect rather than an existing leak.

#### 3. Empty config root passed

Pointing `--config-root` at an empty directory produced:

```text
0 active config files inspected
PASS: Step 6a scope invariant holds
```

A missing package tree, wrong test root, failed copy, or harness error must fail
closed. This is especially important because `--config-root` exists to make
fault injection trustworthy.

The response says four mutations were exercised, but no repeatable scope-audit
test harness was committed. The normal 139-test command does not run or mutate
the scope audit.

**Required resolution:**

1. fail when the config root, package directory, required files, or expected
   consumer definitions are absent;
2. count verified definitions/references and print those observed counts;
3. scan all active control-capable include surfaces, including `scripts.yaml`,
   or derive them from `configuration.yaml`;
4. avoid making correctness depend on optional `unique_id`;
5. commit repeatable fault tests for every claimed regression class plus
   missing-root/missing-consumer cases; and
6. make the scope test part of one normal regression entry point.

### P1 — the cutover contract is internally inconsistent and not fail-closed

Section 8.1 says **“the one file that changes”** is
`brain4_economics.yaml`. Section 8.2 says **“No consumer changes.”** Section
8.3 then requires coverage fail-safe wiring in both decision/reason templates
in `brain4_shadow.yaml`.

Those statements cannot all be true.

The exact current consumers are:

- `sensor.brain4_replacement_risk_acceptable` in
  `brain4_economics.yaml`;
- the decision twin in `brain4_shadow.yaml`; and
- the reason twin in `brain4_shadow.yaml`.

The candidate's numeric state is intentionally independent of its combined
gate. A focused engine check with a stale forecast returned:

```text
price=0.1
coverage_ok=false
reason=forecast_stale
```

The Jinja candidate likewise publishes `calc.price` as its state whenever a
price exists, even when `coverage_ok` is false. Preserving the entity ID without
changing consumers therefore does **not** make the cutover fail-safe: the
existing consumers read the numeric state and never inspect the gate.

At minimum the executable cutover diff must change two files:

1. `brain4_economics.yaml`: replace the v3 producer and gate
   `brain4_replacement_risk_acceptable` on an explicitly true
   `coverage_ok`; and
2. `brain4_shadow.yaml`: gate `replacement`, `arb_buy_ok`, `ev_protect` and
   sell eligibility identically in both decision/reason twins.

Missing, non-boolean or unavailable gate attributes must take the conservative
path. The proposed tests must assert the actual rendered decision, reason and
replacement-risk entity under stale forecast, stale current price, invalid
helper, temporal gap and overlap conflict—not merely test the pure engine.

For a new trigger-based template, use current Home Assistant syntax
(`triggers:` with `trigger: state`, `trigger: time_pattern`, and
`trigger: homeassistant`) rather than copying the older singular/platform
spelling into a new contract.

### P2 — detailed documentation still contradicts the response

The design marks §9 superseded, but §10 still says:

> “Widened bridge replay not run — §9. The blocking item.”

The widened replay has now been run repeatedly and the whole-path blocker is a
known counterexample, not an evidence gap.

The deployed candidate header also still says the reference has 71 tests; the
current suite has 139. Before this review transaction, `START_HERE.md` and
`CURRENT_STATE.md` still reported 133 and still described the current-price
fault-parity defect as open.

This transaction corrects the handoff summaries. The detailed design and
candidate header remain implementation-response actions.

## What passed

### Current-price fault parity

`brain4_replacement_shadow.py` now requests the actual latest current-price row
with `skip_unusable=False`. If the entity is currently unavailable, parsing
fails and the surface emits `no_current_price` with `coverage_ok: false`.
Forecast handling correctly remains last-good plus an explicit source-age gate.

The new stub-cursor tests cover unavailable-now/healthy/no-row selection and
pass. Forcing the old last-good call would invalidate the intended behaviour.

### Regression and replay

- engine/surface suite: **139 passed, 0 failed**, locally and live;
- Python compilation: pass;
- clean unmodified-config scope audit: pass, with the false-pass limitations
  above;
- documentation audit: **PASS**, 63 helpers and 218 references;
- source diff whitespace check: clean;
- canonical/mirror Step 6a design: exact match.

The rerun full-July replay covered 1,466 samples from 2026-07-01 04:15 through
2026-07-31 17:30 AEST:

| Measure | Result |
|---|---:|
| Coverage failures | 0 |
| Current interval selected as refill | 1,052 |
| Whole-path counterfactual bridge status changes | 18 |
| Natural `BRIDGE_SHORT` Force Charge samples | 27 |
| Lost requests in the known whole-path counterfactual | 1 |
| Arbitrage gate changes | 0 |
| EV-protect changes | 0 |
| Replacement-risk `false` → `true` changes | 1 |
| Sell eligibility `false` → `true` changes | 10 |

The 2026-07-17 13:01 counterexample remains unchanged: reusing pricing refill
timing as bridge survival timing changes the horizon 24 h → 0 h, required energy
79.5 → 1.5 kWh and `SHORT` → `SURPLUS` during a real `BRIDGE_SHORT` request.

### Live safety

- source/live hashes match for every artifact changed by `557f9db`;
- Home Assistant Core 2026.7.3, Supervisor 2026.07.5 and HAOS 18.1 are healthy
  and supported;
- configuration check: valid;
- active and dismissed repairs: none;
- no Brain4/replacement system errors;
- Brain4 armed, shadow mode off, override `Auto`;
- data fresh with no stale entities;
- decision and inverter: `Self Use`;
- live v3 replacement: 0.18 and still feeding control;
- Jinja and Python v4: 0.1817, exact parity, all gates true,
  `feeds_decision: false`;
- latest apply trace completed normally and stopped as a no-op because the
  requested mode was already correct.

## Acceptance sequence

1. Keep v3 live and both v4 surfaces shadow-only.
2. Repair the scope audit's fail-closed root/consumer detection and full active
   control-surface coverage.
3. Commit repeatable adversarial tests and make them part of the normal suite.
4. Rewrite §8 as an exact two-file-or-more diff that gates every consumer,
   including `brain4_replacement_risk_acceptable` and both twins.
5. Add rendered fault-path tests proving stale/invalid/conflict states cannot
   sell, arbitrage-buy or EV-protect.
6. Reconcile §10 and the stale candidate test-count header.
7. Re-run regression, adversarial scope tests, documentation audit,
   configuration check, same-instant parity, full-July replay, live consumer
   search and apply-path simulation.
8. Require explicit promotion approval and the normal backup/rollback gate.
9. Keep whole-path Step 6a blocked until a distinct bridge recovery horizon
   preserves all 27 recorded recovery requests.

## Final status

- **Current live system:** `PASS`, healthy and unchanged.
- **Inert pricing-only shadow:** `PASS`.
- **Response `557f9db` as closure of promotion blockers:** `FAIL`.
- **Pricing-only promotion:** withheld.
- **Whole-path Step 6a:** `NO-GO`.
- **Step 6b:** unchanged and still gated.
