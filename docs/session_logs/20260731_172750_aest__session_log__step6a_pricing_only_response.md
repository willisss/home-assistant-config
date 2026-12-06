# Session log: Step 6a pricing-only re-review response — real scope guard, contract, fault parity

**AI-WRITE-SYNC:** `jarrah-tempest-quill-2073`
**Observed predecessor marker:** `crimson-gum-aurora-5826` (commit `ae2fabb`,
`docs/brain_v4/step6a-pricing-only-re-review-20260731.md`)

**When:** 2026-07-31 17:27 AEST
**Scope:** shadow engines, a new audit script, docs. **No live Brain4 decision,
actuator, helper or work-mode path changed.** Brain4 stayed `Self Use`, sole
work-mode writer, v3 still the only replacement price feeding control.

Markers were observed and declared **before** the first repository edit.

---

## Review outcome

`PASS_WITH_NOTES` for the inert pricing-only shadow; **promotion approval
withheld** pending two P1 actions; whole-path Step 6a remains `NO-GO`.

All three findings reproduced against source before acceptance. All held.

## P1 — the "permanent scope fixture" was not configuration-aware. FIXED.

**Accepted without reservation, and the criticism is exact.** My fixture asserted
that the pure engine module did not expose a `bridge_horizon_hours` symbol, and
read **zero** YAML —

```
grep -cE "yaml|packages/|brain4_shadow|brain4_economics" \
  config/scripts/test_brain4_replacement_engine.py   ->  0
```

— so it could not fail on a repointed bridge consumer, a Step 6a entity feeding
the bridge, a YAML-only edit, or one twin diverging from the other. **A guard
that cannot fail on the regression it names is decoration**, and I shipped it as
"permanent defence".

Replaced with `config/scripts/brain4_scope_audit.py`, which inspects active
configuration (`packages/*.yaml` + `automations.yaml`; comments stripped;
`.bak_`/`.pre_` excluded) and asserts:

1. no Step 6a entity referenced outside its own packages (scorecard allowed as an
   explicit shadow observer);
2. every **direct** horizon consumer still reads `sensor.brain4_hours_until_refill`;
3. no bridge-chain sensor references a Step 6a output, and the pricing candidate
   never reads the bridge horizon.

**Fault-testing the guard changed it twice — both worth recording:**

* **False positive on its first run.** It flagged `brain4_bridge_available_kwh`
  for not reading the horizon. Checked before believing it: that sensor composes
  `usable_battery + conservative_solar_until_refill` and **never** read the
  horizon directly. Verified direct-reference counts — `bridge_required` **6**,
  `conservative_solar_until_refill` **1**, `bridge_available` **0**. The
  *invariant* was wrong, not the config. Split into direct-horizon consumers vs
  the wider bridge chain.
* **The first fault injection was meaningless.** Every injected violation
  "passed" because the config root was hardcoded to `/config`, so the harness
  audited the real tree instead of the mutated copy. Added `--config-root`.
  An untested guard is indistinguishable from a decorative one — which is
  precisely the defect being fixed, so this mattered more than it looked.

Re-run against mutated copies it now fails correctly on all four regression
classes (horizon repointed; bridge consumer reading a Step 6a entity; pricing
candidate reading the bridge horizon; unrelated package referencing Step 6a), and
passes clean against live config.

## P1 — cutover contract incomplete and contradictory. FIXED.

Correct on both counts.

* The §8 trigger list omitted `input_number.brain4_forecast_max_age_min` and
  `input_number.brain4_data_max_age_min`, **even though the deployed shadow
  already triggers on both** — following the written instructions would have
  promoted a sensor that ignored a freshness-policy change.
* §9 still described the widened replay as not run and recommended the whole-path
  option, contradicting §13.

§8 is now **one authoritative pricing-only cutover contract**: complete
eight-input trigger list, exact consumer diff (no consumer changes — entity_id
preserved), fail-safe wiring for both twins with the `str.replace` warning,
acceptance tests, rollback, deploy sequence. §9 is marked **SUPERSEDED — do not
execute**, retained as the record of why the question was asked.

## P2 — Python reference masked current-price unavailability. FIXED.

Correct. The surface used the last-good default, so it could serve a usable price
while `sensor.amber_general_price` was `unavailable` *now* and publish
`price_fresh`/`inputs_valid`/`coverage_ok` true — while the Jinja candidate fails
closed immediately via `has_value()`. The reference would have disagreed with the
candidate in exactly the failure it exists to model.

Now `skip_unusable=False` for the current price; forecast keeps last-good plus its
age guard. Added surface tests with a stub cursor (last-good vs actual-latest
divergence when unavailable, agreement when healthy, no-rows). Mutation-verified:
forcing `skip_unusable=True` fails 3 tests.

## Validation

* engine + surface tests **139/139** (71 → 114 → 133 → 139 across three rounds);
* new scope audit: **PASS** live, and **fails correctly on all four injected
  regressions**;
* documentation audit: **PASS**;
* `check_config`: valid;
* canonical/mirror md5 parity for the Step 6a design: **MATCH**;
* same-instant Python/Jinja parity: exact (0.1833 both, all gates equal);
* live at close: `sensor.brain4_decision` `Self Use`, `select.fox_work_mode`
  `Self Use`, `sensor.brain4_expected_replacement_price` **0.1814 — v3 still
  live**.

## Status

Step 6a: **shadow, pricing-only**. Promotion still requires explicit approval and
the backup/rollback gate. Whole-path remains `NO-GO` — the bridge still needs its
own survival/recovery horizon, replayed against all 27 recorded `BRIDGE_SHORT`
samples with zero lost requests. Deliberately not attempted.

Step 6b: unchanged, gated on 6a and its own unmet soak.
