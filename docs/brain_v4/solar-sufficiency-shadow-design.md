# Brain4 Solar Sufficiency and Midday Insurance Shadow

**Status:** analytical source from 2026-07-22; guarded canary input from
2026-07-24. The source has no service/actuator path. Its output can reach Brain4
only through the separately enabled exact-ranked insurance request, with <=3c
and <=55% independent caps. The unified scorecard remains observation-only.

**Ranked-action warning (updated 2026-07-24):** the calibrated shortfall
probability, energy recommendation and target remain useful. The source's own
`insurance_action` and `in_ranked_buy_window` still use the defective incumbent
ranked entity and are diagnostic only. The guarded live canary deliberately
ignores those attributes and consumes the exact ranked engine/freshness binary.

## Purpose

The shadow answers a narrower question than the main arbitrage controller:

> Given the energy already in the battery, the uncertain solar still to arrive,
> expected daylight demand, and the coming night's demand, how likely is a dawn
> shortfall—and how much cheap midday grid energy would insure the conservative
> case?

This is the useful form of “the afternoon looks disappointing.” It does not try
to predict weather perfectly. It combines several imperfect signals, keeps the
uncertainty visible, and produces a bounded recommendation that remains inert.

## Components and mutation boundary

| Component | Role | Write authority |
|---|---|---|
| `brain4_solar_sufficiency_shadow.py` | Computes solar/load/battery distributions and the insurance recommendation | Recorder and custom archive `SELECT` only; emits JSON |
| `brain4_solar_forecast_archive.py` | Saves Solcast today/tomorrow half-hour curves every 30 minutes | `CREATE TABLE` and `INSERT IGNORE` in `brain4_solar_forecast_archive` only |
| `brain4_solar_sufficiency_shadow.yaml` | Publishes the two sensors and runs the archive tick | No inverter, EV, helper, or Brain4 action |
| `brain4_insurance_decision_shadow.py` / `.yaml` | Applies persistence, hysteresis, exact-ranked planning and independent canary gates | Python remains SELECT-only; package has no action; request may feed Brain4 |

The detailed Solcast curve is read from
`/config/solcast_solar/solcast.json`. Home Assistant exposes the same large
`detailedForecast` attribute through the API, but Recorder does not retain it;
the recorded state attributes contain only a small summary. Reading the
integration cache is therefore deliberate and avoids pretending that Recorder
contains data it does not.

Recorder can likewise retain `sun.sun`'s state while omitting volatile astronomy
attributes such as `next_setting`. During daylight the engine prefers a valid
recorded `next_setting`, but falls back to the end of the final positive Solcast
half-hour slot. The output exposes `daylight_end_at` and `daylight_end_source` so
the boundary is auditable without weakening the no-HA-token isolation contract.

The dedicated MariaDB table stores UTC snapshot and slot timestamps, a Brisbane
target date, horizon minutes, source entity, and P10/P50/P90 kW. The initial seed
on 2026-07-22 contained 96 slots across two target days. An initial UTC/local-day
normalisation issue affected 40 rows; all 96 rows were backed up to
`brain4_solar_forecast_archive_bak_pre_local_date_20260722` before those 40
`target_date` values were corrected. Normal operation remains append-only.

## Published entities

| Entity | State | Key attributes |
|---|---|---|
| `sensor.brain4_solar_sufficiency_shadow` | estimated shortfall probability (%) | calibrated remaining solar P10/P50/P90, daylight and night load quantiles, capture/revision factors, battery margins, insurance kWh/target SoC/action, confidence, archive health |
| `sensor.brain4_midday_insurance_shadow` | recommended grid purchase (kWh) | action, target SoC, conservative dawn margin, current price/ranked-window context, confidence |

`insurance_action` is one of `not_needed`, `outside_midday_window`,
`price_too_high`, `wait_for_ranked_buy`, or `buy_insurance_shadow`. Even the last
value is an observation, not permission to charge.

## Model

### Solar

The engine integrates the remaining Solcast P10/P50/P90 half-hour curve to
sunset. It then calibrates that curve with three independent observations:

1. A recency/season/day-type weighted distribution of actual PV divided by the
   prior day's Solcast forecast. Recorder provides a bootstrap history while the
   permanent archive grows.
2. Today's measured PV capture versus the elapsed forecast, damped so a noisy
   partial day cannot dominate.
3. Downward forecast revisions over comparable archive snapshots. Revision
   weighting stays neutral until at least two distinct snapshots exist and one
   is at least 90 minutes older.

The conservative solar case never rises because of a poor capture ratio or a
downward revision. Weather condition is reported as context/confidence only:
Solcast already models weather, so applying a second cloud/rain haircut would
double-count the same evidence.

### Load and battery

Remaining daylight load comes from 210 days of native `fox_load_power`
long-term statistics over the actual remaining hours. The coming-night
P10/P50/P90 values come from `sensor.brain4_load_distribution_shadow`.
That distribution is whole-site and already contains historical EV sessions;
the model does not add a second EV reserve.

For each solar/load quantile combination, energy at sunset is projected with
95% solar-to-battery efficiency and bounded by physical battery capacity. The
dawn margin is then:

```text
sunset battery - on-grid floor - safety buffer - night load
```

Shortfall probability is the fraction of a 19 x 19 x 19 quantile grid whose
margin is negative. The conservative insurance amount covers the P10-solar,
P90-daylight-load, P90-night-load deficit, adjusted for round-trip efficiency,
then capped by battery headroom and 15 kWh.

The action label additionally requires daylight between 09:00 and 15:30, price
at or below `brain4_buy_limit`, and the existing ranked-buy window. These gates
make the recommendation price-aware but do not cause any action.

The last ranked gate is now a known observation defect, not a valid timing
signal. Live Amber rows use explicit mixed-duration `start_time`/`end_time`
intervals and `nem_date` is the interval end; the ranked template treats it as
the start plus 30 minutes. Keep probability/recommendation scoring separate from
the broken action label until exact intervals replace it.

## First live evidence

At 21:00 AEST on 2026-07-22, after valid configuration, narrow reloads, and the
initial archive-date correction:

- the 29-day bootstrap calibration found actual/prior-day-forecast capture
  P10/P50/P90 of **0.534 / 0.692 / 0.815** (28.2 effective days);
- today's actual PV was **12.4 kWh** against **20.063 kWh** elapsed P50 forecast;
- night-load P10/P50/P90 was approximately **4.77 / 5.62 / 8.93 kWh**;
- the battery held about **17.5 kWh**, leaving a conservative dawn margin near
  **3.1 kWh**;
- shortfall probability was **0.0%**, recommendation **0.0 kWh**, action
  `not_needed`, confidence `medium`, and `error: null`;
- archive health was 96 rows, one snapshot, two Brisbane target days. Revision
  adjustment correctly remained neutral while only one snapshot existed.

The capture distribution is the important early finding: at this site, relying
on the headline prior-day forecast without calibration would often be materially
optimistic.

### First daylight repair — 2026-07-23

The first daylight execution initially failed because Recorder's newest
`sun.sun` attributes contained only `friendly_name`; passing the missing
`next_setting` to `datetime.fromisoformat` raised a TypeError. The sensor therefore
continued to display its last successful pre-dawn result. The endpoint resolver
was changed to the audited fallback above and regression-tested for both missing
and present `next_setting`.

After `check_config: valid` and a `command_line.reload`, the live sensor updated
at 07:01 AEST with `daylight: true`,
`daylight_end_source: solcast_last_positive_slot`, a 17:30 AEST curve endpoint,
current forecast/archive ages, and `error: null`. The result remained
observation-only; Brain4, inverter and EV posture did not change.

## Isolation and verification

The package contains no actuator service. The analytical engine has no Home
Assistant token and its SQL is SELECT-only. The archive writer can mutate only
its own table.

```bash
grep -R -n -E \
  "sensor\.brain4_(solar_sufficiency|midday_insurance)_shadow" \
  /config/packages/*.yaml | grep -v brain4_solar_sufficiency_shadow

grep -R -n -E \
  "select\.fox_work_mode|number\.eva_charge_current|select_option|set_value" \
  /config/packages/brain4_solar_sufficiency_shadow.yaml \
  /config/scripts/brain4_solar_*.py
```

The first command must return nothing. The second may match only the package's
isolation comment, never an action or service call.

Because a separate observation-only consumer now exists, the full standing
consumer check is:

```bash
grep -R -n -E \
  "sensor\.brain4_(solar_sufficiency|midday_insurance)_shadow" \
  /config/packages/*.yaml /config/scripts/*.py \
  | grep -vE 'brain4_solar_sufficiency_shadow|brain4_insurance_decision_shadow|brain4_shadow_scorecard'
```

It must return nothing. The allow-list contains only the defining engine/package,
the isolated decision shadow and health scorecard—not a live controller.

Tests:

```bash
python3 -m unittest \
  docs/brain_v4/Ground-Up-Model/tests/test_brain4_statistical_shadows.py \
  docs/brain_v4/Ground-Up-Model/tests/test_brain4_solar_sufficiency_shadow.py
```

## How future Brain iterations should use it

Keep this as a separate analytical function with a small, versioned interface;
do not paste its calculations into the twin Brain4 decision/reason templates.
A future Brain should consume a validated risk contract, not reach into every
raw attribute.

A strict automatic-promotion sequence remains:

1. Collect at least 30 distinct archive target days and more than one weather
   regime. Verify Solcast P10/P50/P90 coverage, bootstrap-capture stability,
   archive freshness, and shortfall-probability calibration.
2. Replay the proposed consumer against Recorder. Compare avoided dawn
   shortfalls with unnecessary grid energy later displaced by solar or exported,
   missed cheaper slots, total cost, and added inverter mode starts.
3. Keep `sensor.brain4_insurance_decision_shadow` running as the versioned
   decision-policy consumer. Its exact-ranked plan now feeds only the bounded
   canary request; the raw source and its presentation action remain non-live.
4. Score its implemented two-scan persistence and 40%/20% risk hysteresis against
   replay and live outcomes; do not retune from a single weather day.
5. Preserve its dual cap: both recommended energy and target SoC. Never translate
   any shadow label into an unbounded Force Charge.
6. Fail closed: missing/stale/low-confidence output means no new insurance
   action. Preserve bridge/overnight safety logic. EV charging may share an
   approved canary window only through its own 12/6/0 A laundry-safe live law;
   this source must never write the EV directly.
7. Record every proposed/applied insurance decision with input age, risk,
   recommendation, chosen price slot, energy actually bought, and eventual
   surplus/shortfall outcome.
8. Widen the bounded canary only with explicit approval after scorecard value
   evidence and a rehearsed rollback. The 2026-07-24 3c/55% canary was an
   explicitly approved acceleration, not evidence that the 30-day gate passed.

The decision-shadow implementation and its future canary interface are specified
in `docs/brain_v4/insurance-decision-shadow-design.md`.

Recommended promotion metrics are calibration/coverage (including Brier score),
prevented shortfall kWh, unnecessary bought kWh, bought energy later spilled or
exported, missed cheaper-price regret, total cost delta, and inverter mode
starts per day. Optimising only “never ran short” would simply encourage chronic
over-buying.

## Rollback

Remove or restore the package/scripts from their `.bak_pre_*` copies, validate,
then reload `shell_command`, `command_line`, `template`, and `automation`. The
custom archive is analytical and need not be deleted to disable the shadow.
