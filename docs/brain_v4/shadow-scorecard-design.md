# Brain4 unified shadow scorecard

**Status:** live observation layer, deployed 2026-07-22. It is not a controller
and no live decision consumes it.

## Purpose

Brain4's shadows answer different questions, but previously had to be inspected
one at a time. `sensor.brain4_shadow_scorecard` provides one evidence surface for:

- whether the load, price, solar, insurance-decision, ranked scheduling,
  EV modulation, EV reserve-recovery and ledger shadows are present and current;
- whether completed load quantiles and price probabilities are becoming calibrated;
- how much the EV modulation shadow differs from the live binary controller;
- whether ranked scheduling is healthy and accumulating eligible/zero-eligible
  completed days;
- whether EV recovery is healthy, isolated, observing natural episodes and
  exposing its departure/source blockers;
- whether inverter work-mode transitions have a matching Brain4 apply audit; and
- whether each evidence stream has accumulated enough independent days to review.

The scorecard does not turn a collection of healthy sensors into permission to
actuate. It makes promotion reviews repeatable and exposes weak evidence early.

## Implementation and isolation

| File/entity | Role |
|---|---|
| `config/scripts/brain4_shadow_scorecard.py` | SELECT-only Recorder/statistics analysis; emits JSON |
| `config/packages/brain4_shadow_scorecard.yaml` | one `command_line` sensor, every 15 minutes |
| `sensor.brain4_shadow_scorecard` | presentation and review evidence |

Isolation is structural:

- the Python engine has no HA token and no service-call path;
- its SQL statements are SELECT-only;
- the package defines no automation, action, service or target; and
- no Brain4, inverter, EV or safety package references the scorecard entity.

Standing checks:

```bash
grep -R -n "sensor.brain4_shadow_scorecard" /config/automations.yaml /config/packages/*.yaml
# expected: no output (the defining package uses a name/unique_id, not the entity_id)

grep -n -E '(^|[[:space:]])(automation:|action:|service:|target:)' \
  /config/packages/brain4_shadow_scorecard.yaml
# expected: no output
```

## Metrics and interpretation

`status` has four possible values:

| State | Meaning |
|---|---|
| `degraded` | a component is missing/stale/erroring, or ledger age is unavailable/over 20 minutes |
| `attention` | infrastructure is healthy but a review item exists, such as an unaudited work-mode transition or mature-model calibration failure |
| `building` | healthy and no alert, but one or more evidence-depth gates are still young |
| `observing` | current checks pass and minimum evidence-depth gates are met; still not cutover authority |

Important attributes:

- `component_health`: state, age, confidence and error for every shadow family;
- `load_outcome_days`, P10/P50/P90 coverage and P50 MAE: one completed upcoming-
  night forecast per local day, scored against native `fox_load_power` long-term
  statistics over the exact predicted interval;
- `promoted_load_*`: a separate calibration of the **live-promoted**
  median-hour-of-day load model. One saved output nearest 17:00 AEST per day is
  scored over its own stored sunset-to-dawn horizon against native load less
  TeslaMate's measured charger power. It reports directional bias, MAE/RMSE,
  under-/over-forecast counts, ±1 kWh coverage, a P90 observed shortfall and
  minimum telemetry coverage. This is not the similarly named whole-site
  statistical-distribution shadow metric above;
- `garage_ceiling_light_*`: read-only energy observation over the same completed
  saved overnight windows. It exposes active/high-energy night counts and
  total/mean/max/latest energy plus coverage, after the 2026-09-07 calibration
  audit identified garage-light usage as a material contributor to several load
  outliers. It is not a load-model input, a scorecard alert or a light-control
  path;
- `price_outcome_days`, buy/sell Brier scores and event rates: one forecast per
  local day, scored only after its 24-hour outcome window closes;
- `ranked_*`: current engine health/reason, budget/spend, schedule counts and
  distinct completed/eligible/zero-eligible/fail-closed days;
- `ev_*divergence*`: time-weighted 24-hour difference between modulation shadow
  and live current, not an event-row average;
- `ev_recovery_*`: current policy/SoC/latch/energy/deadline/blockers plus
  distinct observation, natural-episode, planned, policy-opportunity,
  source-blocked and uncovered days;
- `mode_*`: collapsed real `select.fox_work_mode` transitions over 24 hours,
  matched within five seconds to `input_datetime.brain4_last_action_at`; and
- `maturity_blockers` / `attention_reasons`: explicit reasons the headline state
  has not progressed.

The initial minimum-depth checks are seven completed load/price outcomes,
14 Solcast target days, 14 Amber calibration days, three completed ranked days
(including one eligible and one zero-eligible day), and seven recovery
observation days including at least one natural recovery episode. The recovery
departure contract and source coordinator are also explicit maturity blockers.
These are readiness to review, not sufficient evidence for promotion; the
individual design documents retain their stricter gates.

## First live evidence — 2026-07-22 21:28 AEST

- Five of five components were healthy; ledger age was 1.1 minutes.
- Only one completed load and one completed price outcome existed, so calibration
  percentages and Brier scores are illustrative only.
- EV divergence had 24.0 observed hours, mean absolute difference 3.95 A, and
  380.1 divergent minutes. This includes unplugged/idle periods and is an
  opportunity indicator, not captured-value proof.
- The 24-hour work-mode audit found 18 transitions and three unaudited ones:
  a 30-second `Self Use -> Back-up -> Self Use` readback transient and a legacy
  cheap-price Force Charge at 14:36. The latter's writer was removed in the same
  deployment. These historical rows keep status at `attention` until they age
  out of the 24-hour window; that is expected.

## Insurance-decision expansion — 2026-07-23

This expansion increased the component-health set from five to six entries. The
additional
`insurance_decision` component checks
`sensor.brain4_insurance_decision_shadow` for state, age and `error` on the same
30-minute health boundary as the other analytical shadows. This is observability
only: the scorecard reads the decision shadow from Recorder and remains unable to
authorize or apply it.

From 2026-07-24 the insurance entity is also an input to a separately gated live
canary request. This does not change scorecard authority: the scorecard remains
read-only and must never be treated as the canary enable. Its component-health
check now observes a live policy input, not an isolated shadow.

On the second narrow reload at 10:51 AEST (after the new sensor's first Recorder
row existed), all six components then present were healthy and the decision component was
`waiting_ranked_buy`, age 0.6 minutes, `error: null`. Scorecard status remained
`attention` only because three known historical unaudited work-mode transitions
were still inside the rolling 24-hour window.

## Ranked and EV-recovery expansion — 2026-07-23

The component-health set now contains eight entries. The new `ranked` component
checks `sensor.brain4_ranked_shadow` on a three-minute boundary and treats any
current `fail_closed` status as unhealthy. It reports budget/spend, buy/sell
window state, schedule counts and distinct completed-day evidence for the
three-day soak gate.

The new `ev_recovery` component checks
`sensor.ev_reserve_recovery_shadow` on a 30-minute boundary. It also proves the
published isolation contract remains intact (`shadow_only`, both feed flags and
`actuation_path`), and exposes policy state, SoC, latch, grid kWh, deadline,
forecast coverage, strict/counterfactual current and distinct-day episode
evidence.

Expected policy blockers do not mark infrastructure unhealthy. In particular,
`source_coordination_not_ready`, the default 06:00 deadline and the absence of a
natural <=35% episode keep the headline at `building`; they do not produce
`degraded`. Missing/stale/erroring components, a ranked `fail_closed`, or an EV
recovery isolation-contract breach do degrade it.

First expanded live run at 20:53 AEST reported `building`, all 8/8 components
healthy, ranked `ok` with 11 buy schedule rows, and EV recovery
`target_reached` at 56% with 0 kWh and 0 A. New maturity evidence correctly
started at zero completed ranked days, one recovery observation day, zero
natural recovery episodes, a missing departure contract and source coordination
not ready.

At 20:59 the Tesla Fleet-backed location and charge-current entities became
`unavailable`. Recovery failed closed with `location_invalid` and strict 0 A.
A targeted 21:02 scorecard refresh correctly changed the headline to
`attention` with `ev_recovery_inputs_unhealthy`, while preserving 8/8
infrastructure health and `error: null`. This validates that current-input
failures are visible without being confused with a missing or broken shadow
component.

The ranked 60-second stream and recovery attribute history are aggregated to
one compact SQL row per local day before entering Python. This bounds Recorder
transfer and runtime as the 35-day evidence window fills; the validated live
dry run completed in about six seconds.

## How future Brain iterations should use it

1. Use the scorecard as the first triage surface, then inspect the owning shadow's
   full attributes and design document. Do not tune from the headline alone.
2. Wait for completed outcome windows and distinct days. Frequent sensor refreshes
   are not independent samples.
3. Treat calibration as a gate: coverage should broadly match the named quantile,
   and probability skill should beat a simple base-rate benchmark over a useful
   sample. The scorecard reports raw evidence but does not declare causality.
4. Replay a proposed policy against Recorder history and include all control side
   effects before proposing integration.
5. Integrate one bounded output at a time behind a feature flag, with persistence,
   hysteresis, physical caps and the existing armed/fresh/manual safety gates.
6. Require explicit cutover approval. Keep the original shadow and scorecard
   running during a reversible comparison period after any promotion.

For mode chatter, use `mode_transition_details` to distinguish audited Brain4
decisions from external/device transitions before changing thresholds. A high
transition count with every row audited is a tuning question; any unaudited row
is a control-path/integration investigation first.

## Validation and reload

Run the regression test:

```bash
python3 -m unittest docs/brain_v4/Ground-Up-Model/tests/test_brain4_shadow_scorecard.py
python3 docs/brain_v4/Ground-Up-Model/tests/test_brain4_ranked_engine.py
python3 docs/brain_v4/Ground-Up-Model/tests/test_ev_reserve_recovery_shadow.py
```

After configuration validation, `command_line.reload` is sufficient for this
package. Verify `error: null`, current component ages, expected maturity blockers,
the isolation greps above, and recent container logs.
