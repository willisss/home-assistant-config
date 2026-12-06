# Brain4 Step 6a Pricing-only Re-review

**Reviewed:** 2026-07-31 17:13 AEST
**Reviewed commit:** `8694d2f25d1c577c8076ebd26ed871be15d61c65`
**Observed predecessor AI-WRITE-SYNC:** `cobalt-wattle-meridian-4409`
**AI-WRITE-SYNC:** `crimson-gum-aurora-5826`
**Decision:** `PASS_WITH_NOTES` for the inert pricing-only shadow; **cutover
approval remains withheld** pending the two P1 actions below. Whole-path Step 6a
remains `NO-GO`.

## Executive decision

Commit `8694d2f` correctly accepts the bridge counterexample and scopes the
candidate to replacement pricing only. The new current-price age gate,
unavailable-knob handling, Python diagnostics and reason propagation work as
claimed. All 133 engine tests pass, the Home Assistant configuration is valid,
the live files match source, the documentation audit passes, and the v4 surfaces
remain isolated from every decision and actuator.

That is enough to accept the implementation as a safe shadow. It is not enough
to approve promotion:

1. the claimed permanent scope fixture does not inspect Home Assistant
   configuration or consumers, so it cannot detect the regression it is meant
   to prevent; and
2. the cutover documentation omits two required triggers and retains stale,
   contradictory whole-path guidance.

There is also a P2 parity defect in the Python reference: it deliberately reads
the last usable current-price row, while the Jinja candidate fails immediately
when the current price is unavailable. This does not affect control because the
Python surface is reference-only and the Jinja candidate is also still shadow.

No live controller, automation, helper, selector, decision or actuator was
changed during this review. v3 remains the only replacement-price input to live
control.

## Review scope

- source and documentation changes in `8694d2f`;
- all 133 pure-engine tests plus source-level scope and consumer searches;
- canonical/mirror documentation parity and the documentation audit;
- full-July replay with the new price-age gate;
- deployed file hashes, direct Python execution and live v4 Jinja attributes;
- Home Assistant configuration, repairs, health, logs and the latest Brain4
  apply trace;
- live v3/v4 consumer isolation and sole-writer posture.

## Findings

### P1 — the “permanent regression fixture” is not configuration-aware

Current isolation is clean, but the automated defence is not.

`test_brain4_replacement_engine.py` imports the pure engine only. Its scope test
asserts that the Python module does not expose an arbitrary
`bridge_horizon_hours` symbol and proves the July 17 arithmetic counterexample.
It does not read `brain4_replacement_v4_shadow.yaml`, `brain4_shadow.yaml`,
`brain4_economics.yaml`, or either decision/reason twin. It therefore cannot
fail if a future edit:

- repoints a bridge consumer to a pricing-only refill horizon;
- makes a Step 6a entity or attribute feed the bridge;
- changes only active YAML while the pure engine remains untouched; or
- updates one twin/consumer and leaves another on a different contract.

The package comment’s manual `grep` checks only whether the candidate package
itself contains `sensor.brain4_hours_until_refill`. That is useful, but it does
not prove that no bridge consumer was repointed to another candidate output.

**Required before pricing-only cutover:** add an automated repository-level
scope test or audit that strips comments and inspects active configuration. It
must assert that bridge recovery consumers remain on the v3 bridge horizon and
that no Step 6a pricing entity/attribute feeds bridge recovery. Run it beside
the engine suite/documentation audit, not as a hand-run note.

### P1 — the written cutover contract is incomplete and contradictory

The design says cutover triggers must cover every input, but its proposed
trigger list omits both newly required age-policy helpers:

- `input_number.brain4_forecast_max_age_min`
- `input_number.brain4_data_max_age_min`

The deployed shadow correctly triggers on both. Following the written cutover
instructions as-is could create a promoted sensor that does not rerender when a
freshness policy changes.

The design’s earlier replay/option sections also still say the widened bridge
replay has not run and recommend a whole-path option, while its later response
section records the opposite conclusion. Before this transaction,
`START_HERE.md` and `CURRENT_STATE.md` still presented an undifferentiated Step
6a `NO-GO` and still reported 114 rather than 133 tests. The parity audit passed
because it checks file equality, not semantic freshness.

This transaction corrects the handoff summaries. The detailed design still
needs one coherent pricing-only cutover contract with the complete trigger
list, exact consumer diff, rollback, and acceptance tests. Until then, it is
review evidence—not an executable change plan.

### P2 — Python reference masks current-price unavailability

`brain4_replacement_shadow.py` asks `latest(cur, PRICE_ENTITY)` with
`skip_unusable=True`, the default. If `sensor.amber_general_price` is currently
`unknown` or `unavailable`, the reference can continue using the last usable
row for up to `brain4_data_max_age_min` and publish `price_fresh`,
`inputs_valid`, and `coverage_ok` as true.

The Jinja candidate instead requires `has_value()` and fails closed
immediately. The newly corrected knob loop already uses
`skip_unusable=False`; current price should use the same actual-latest-state
rule.

**Required for exact fault parity:** query the actual latest current-price row,
fail with `no_current_price`/invalid inputs immediately when it is unusable,
retain a separate last-good diagnostic only if useful, and add a surface-level
test for the unavailable-current-price case.

## What passed

### Source response

- current-price freshness is now part of the combined gate;
- both age-policy helpers are present in the deployed Jinja trigger set;
- unknown/unavailable knobs no longer fall back silently to older good rows;
- Python attributes expose the new freshness, validity and overlap diagnostics;
- the engine’s specific failure reason is preserved at the Python surface;
- canonical/live Step 6a documents are in the audit parity set;
- the implementation remains explicitly pricing-only and does not repoint the
  shared bridge horizon.

### Regression and replay

`python3 config/scripts/test_brain4_replacement_engine.py`:

- **133 passed, 0 failed**.

The full-July replay covered 1,465 samples from 2026-07-01 04:15 through
2026-07-31 17:00 AEST:

| Measure | Result |
|---|---:|
| Coverage failures with the new price-age gate | 0 |
| Current interval selected as refill | 1,052 |
| Bridge status changes in the known whole-path counterfactual | 18 |
| Natural `BRIDGE_SHORT` Force Charge samples | 27 |
| Lost requests in the known whole-path counterfactual | 1 |
| Arbitrage gate changes | 0 |
| EV-protect changes | 0 |
| Replacement-risk `false` → `true` changes | 1 |
| Sell eligibility `false` → `true` changes | 10 |

The known 2026-07-17 13:01 bridge failure remains reproducible if pricing refill
timing is reused as bridge survival timing. That is expected and is why
whole-path Step 6a remains `NO-GO`. The pricing-only scope leaves that live path
untouched.

### Documentation and configuration

- documentation audit: **PASS**, 63 helpers and 218 references;
- canonical/mirror parity: exact for the Step 6a design and both prior review
  documents;
- Python compilation: pass;
- Home Assistant configuration: valid;
- source diff whitespace check: clean.

### Live verification

- deployed candidate, reference scripts/tests and Step 6a documents were
  byte-identical to source before this review write;
- direct Python shadow execution returned `status: ok`, `reason: ok`,
  `coverage_ok: true`, `price_fresh: true`, no overlap conflict and
  `feeds_decision: false`;
- live Jinja v4: 0.1833, all gates true, no overlaps/conflicts,
  `feeds_decision: false`;
- live Python reference: 0.1833 and exposing the new diagnostic attributes;
- live v3 replacement: 0.1814 and still feeding decisions;
- Brain4 decision and inverter mode: `Self Use`;
- Brain4 armed, shadow mode off, override `Auto`;
- operational freshness true with no stale entities;
- no active or dismissed repairs;
- no matching Brain4 replacement errors;
- latest Brain4 apply trace completed normally and made no write because the
  requested mode already matched the inverter.

Platform at review: Core 2026.7.3, Supervisor 2026.07.5, HAOS 18.1, supported
and healthy. Recorder size was approximately 6.0 GiB.

## Acceptance sequence

1. Keep v3 live and all Step 6a outputs shadow-only.
2. Add the configuration-aware scope/consumer regression test.
3. Reconcile the detailed design into one pricing-only cutover contract,
   including both age-policy triggers and every exact consumer.
4. Align Python current-price unavailability with the fail-closed Jinja
   candidate and add a fault-surface test.
5. Re-run 133+ tests, the new scope audit, documentation audit, configuration
   check, same-instant parity, full-July replay and live isolation search.
6. Require explicit cutover approval and the normal backup/rollback gate.
7. Keep whole-path Step 6a blocked until a distinct bridge recovery horizon
   preserves all 27 recorded `BRIDGE_SHORT` requests.

## Final status

- **Current live system:** healthy and unchanged.
- **Pricing-only Step 6a shadow:** `PASS_WITH_NOTES`.
- **Pricing-only promotion:** approval withheld pending both P1 actions.
- **Whole-path Step 6a:** `NO-GO`.
- **Step 6b:** unchanged and still gated.
