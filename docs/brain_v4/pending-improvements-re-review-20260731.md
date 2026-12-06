# Brain4 Pending Improvements Re-review

**Reviewed:** 2026-07-31 16:20 AEST
**Reviewed commit:** `fcb8661d4e84e6197b3c8de322c611cb2f39460d`
**Observed prior AI-WRITE-SYNC:** `amber-lantern-quarry-3182`
**AI-WRITE-SYNC:** `silver-banksia-comet-6841`
**Outcome:** `FAIL` for Step 6a whole-path cutover; current live v3 remains
healthy and unchanged.

## Executive decision

Do not promote Step 6a or repoint `sensor.brain4_hours_until_refill` yet.

The update correctly repairs stale-forecast, unavailable-helper and conflicting
overlap handling in the Jinja candidate and its pure Python engine. The engine
passes 114 tests, the Home Assistant configuration is valid, the documentation
audit passes, the automatic backup blocker is resolved, and both replacement
implementations remain isolated shadows.

However, the required full-July bridge replay found the material natural episode
that the shorter post-Step-3 replay did not contain. At 2026-07-17 13:01 AEST,
the current interval was eligible at $0.11/kWh against a $0.20 buy limit. The
new definition therefore changed the refill horizon from 24 hours to 0 hours.
During an actual `BRIDGE_SHORT` Force Charge, that collapsed calculated bridge
required energy from 79.5 kWh to 1.5 kWh and changed the counterfactual bridge
state from `SHORT` to `SURPLUS`. A whole-path cutover could consequently stop
the very recovery charge that the bridge requested.

This is a cutover blocker, not a current incident: v3 still feeds every live
consumer and both v4 surfaces publish `feeds_decision: false`.

## Scope

The re-review covered:

- commit `fcb8661` and its 21 changed files;
- the pure replacement engine, Python recorder surface and Jinja shadow;
- all live consumers and isolation boundaries for the replacement and
  self-fund shadows;
- Home Assistant posture, configuration, repairs, backups, logs and recent
  Brain4 apply traces;
- an eight-day post-Step-3 replay and a 1–31 July replay of replacement,
  bridge, decision and economic surfaces;
- canonical/live documentation parity and the documentation audit.

No controller, helper, integration, automation, dashboard, update or actuator
was changed during this review. The only live write is the protocol-required
copy of this transaction's session log.

## What passed

### Replacement engine fixes

The update's primary engine changes are correct:

- temporal coverage is separated from the combined validity gate;
- forecast freshness is measured from the source timestamp and fails closed
  when unavailable or older than the configured maximum;
- the Jinja candidate uses `has_value()` for policy helpers and the current
  price;
- all overlap minutes are counted;
- conflicting overlaps fail the gate, including partial overlaps and both
  input orderings;
- identical-price duplicate intervals remain benign;
- the minute-weighted price and current-interval reconstruction retain exact
  same-instant Python/Jinja parity in the supplied tests.

`python3 config/scripts/test_brain4_replacement_engine.py` passed all 114 tests.
`git diff --check cd36851..fcb8661` is clean.

### Live safety and isolation

- Brain4 is armed; shadow mode is off; the manual override is `Auto`.
- Operational and forecast data were fresh during review.
- Recent Brain4 apply traces finished normally.
- There were no Step 6a/Brain4 replacement errors in the live log.
- `sensor.brain4_expected_replacement_price` v3 remains the only replacement
  price consumed by live control.
- No external consumers of either Step 6a shadow were found.
- Self-fund remains diagnostic only and now explicitly labels its result as
  gross export revenue rather than net profit.

### Backup and platform gate

The previous P0 backup blocker is closed:

- repairs are clear, including dismissed repairs;
- automatic backup `48896b0c` completed on 2026-07-31 15:09 AEST;
- it is protected, includes Home Assistant and the recorder database, and is
  listed at 16,385,536,000 bytes.

The live configuration check returned valid. Home Assistant was healthy and
supported on Core 2026.7.3, Supervisor 2026.07.5 and HAOS 18.1.

## Blocking and material findings

### P1 blocker — refill-start semantics can cancel bridge recovery

The full-July replay evaluated 1,463 recorder samples from 2026-07-01 04:15
through 2026-07-31 16:00 AEST:

| Measure | Result |
|---|---:|
| Temporal coverage failures | 0 |
| Current interval selected as refill | 1,052 |
| Bridge status changes | 18 (1.2%) |
| Natural `BRIDGE_SHORT` Force Charge samples | 27 |
| Those samples no longer `SHORT` under the new horizon | **1** |
| Arbitrage gate changes | 0 |
| EV-protect changes | 0 |
| Replacement-risk changes | 1 (`false` → `true`) |
| Sell-floor eligibility changes | 10 (`false` → `true`) |

The blocking sample was replayed independently in a focused 12:00–14:00 query:

| Field | Recorded/live v3 path | Counterfactual new path |
|---|---:|---:|
| Timestamp | 2026-07-17 13:01 AEST | same |
| Current import / buy limit | $0.11 / $0.20 | same |
| Refill horizon | 24.0 h | **0.0 h** |
| Bridge required | 79.5 kWh | **1.5 kWh** |
| Bridge available | 25.22 kWh | 16.0 kWh |
| Day bridge gap | +20.0 kWh | **−14.5 kWh** |
| Overnight gap | −12.43 kWh | −12.43 kWh |
| Bridge status | `SHORT` | **`SURPLUS`** |
| Decision/reason | `Force Charge` / `BRIDGE_SHORT` | request would be lost |
| Battery SoC | 50% | same |

The engine's `hours_until_refill = 0` is correct for locating the start of the
replacement-price window. It is not sufficient for the bridge's different
question: how much energy is required until the battery has actually recovered
enough reserve. Arrival at a cheap interval is the start of replenishment, not
proof that replenishment is complete.

Required resolution:

1. Keep refill-start timing for the replacement-price window.
2. Give the bridge a distinct survival/recovery horizon, or hold `SHORT`
   hysteretically until the energy gap/reserve is restored.
3. Do not repoint shared bridge consumers as part of Step 6a until the 27
   recorded recovery samples replay with zero lost `BRIDGE_SHORT` requests.
4. Add the 2026-07-17 13:01 case as a permanent regression fixture.
5. Re-run full decision/reason twins and an apply-path simulation before
   cutover.

A pricing-only cutover remains a possible interim, but must explicitly preserve
the current bridge horizon and document the temporary semantic split.

### P1 — current-price freshness is not in the Step 6a combined gate

The Jinja candidate validates that `sensor.amber_general_price` has a numeric
value, but does not age-gate that value. The Python surface likewise selects a
last-good recorder row without a current-price age limit.

The existing live decision path is presently protected by
`sensor.brain4_data_fresh`, which has a 15-minute import-price freshness check.
That protection is external to Step 6a. Before cutover, either:

- add current-price freshness directly to Step 6a `coverage_ok`; or
- make every proposed consumer require both Step 6a `coverage_ok` and the
  global data-fresh gate, and prove both decision/reason twins.

The first option is the clearer fail-closed contract.

### P1 — the Python reference can mask unavailable knobs

`brain4_replacement_shadow.py:54-60` deliberately excludes
`unknown`/`unavailable` rows. The knob loop then reads an older last-good value,
so a helper that is unavailable now can still leave `inputs_valid = true`.
Forecasts have a source-age guard; knobs do not.

The reference is shadow-only, but the claimed input-validity/parity proof should
not depend on a surface that masks current unavailability. Query the actual
latest row first, treat unavailable as invalid, and retain separate last-good
diagnostics only if useful.

### P2 — the live Python entity drops the new diagnostic fields

The Python payload now emits `coverage_temporal_ok`, `forecast_fresh`,
`inputs_valid`, `missing_knobs`, `max_forecast_age_s`, `overlap_min` and
`overlap_conflicts`. The command-line package's `json_attributes` allowlist does
not include them.

This was verified live: direct execution emitted every field, while
`sensor.brain4_replacement_shadow` exposed none of them. The Jinja entity does
expose its own fields, so live control is unaffected; reference parity and fault
explanation are incomplete.

Also preserve the engine's exact failure reason at the Python surface.
Currently any computed gate failure with a price is rewritten to top-level
`reason: insufficient_coverage`, even for stale forecasts, invalid inputs or
conflicting overlaps.

### P1 documentation — passing audit misses material handoff drift

`brain4_documentation_audit.py` passes, but several handoff statements are
stale:

- `START_HERE.md` and `CURRENT_STATE.md` say the widened replay has not run;
- both still say 71 engine tests rather than 114;
- `START_HERE.md` describes self-fund as using real per-tranche cost, while the
  entity correctly declares gross export revenue and excludes profitability;
- `CURRENT_STATE.md` still says to build the EV recovery shadow that already
  exists;
- canonical and live-mirror Step 6a design files differ: 520 versus 381 lines.
  The live mirror lacks the external-review response;
- the audit's parity set does not include the Step 6a design, so it cannot
  detect that divergence.

The minimal handoff summaries are corrected in this review transaction. The
full design/mirror reconciliation and audit coverage remain required before
cutover.

## Other pending Brain work

- **Self-fund SELL:** correctly caveated but still uses gross revenue and a
  current-price capacity basis. Keep diagnostic; redesign before promotion.
- **EV reserve recovery:** remains blocked on Tesla Fleet authorization,
  departure/deadline contract, source coordination and a natural recovery
  episode.
- **Platform noise:** Ecovacs authentication failures, Tesla authorization,
  Shelly RPC noise and Adaptive Lighting warnings remain. They are not Step 6a
  regressions but should be reduced before a change window.
- **Recorder size:** approximately 6.0 GiB; monitor, but no immediate incident
  was found.

## Acceptance sequence

1. Preserve v3 and all current live consumers.
2. Repair the bridge/recovery horizon semantics and add the July 17 fixture.
3. Add current-price age to the combined Step 6a gate.
4. Correct the Python reference's latest-state handling, published attributes
   and exact reason.
5. Reconcile canonical/live Step 6a docs and expand the audit parity set.
6. Re-run 114+ engine tests, configuration check, documentation audit,
   same-instant parity, the full-July widened replay and live isolation search.
7. Require zero lost `BRIDGE_SHORT` recovery requests before considering any
   whole-path cutover.
8. Use the existing maintenance/rollback protocol for any approved promotion.

## Validation evidence

- replacement engine: **114 passed**;
- Home Assistant configuration: **valid**;
- documentation audit: **PASS**, with coverage gaps documented above;
- full-July widened replay: **completed, cutover blocker found**;
- focused July 17 replay: **counterexample reproduced**;
- source diff check: **clean**;
- shadow isolation: **confirmed**;
- automatic backup and repair state: **healthy**;
- live control changes: **none**.
