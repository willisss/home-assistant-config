# Brain4 Insurance Decision and Guarded Canary

**Status:** SELECT-only decision engine plus guarded live canary from
2026-07-24. The engine itself still cannot command Home Assistant, the inverter
or the EV. Its exact-ranked output is consumed only by
`binary_sensor.brain4_insurance_canary_charge_request`, which can request
`Force Charge` through the existing Brain4 decision and sole apply writer.

**Current bounds:** explicit enable, exact ranked-buy freshness, price <=3c/kWh,
09:00-16:00/daylight containment, medium/high confidence, persistent risk latch,
at least 0.1 kWh remaining, and SoC below the lower of the model target and 55%.
Any invalid input fails closed.

**Interval repair (2026-07-24):** the engine now consumes
`sensor.brain4_ranked_shadow`, requires `status: ok` and age <=3 minutes, and
preserves exact `start_time`, `end_time` and mixed interval duration. The broken
incumbent `sensor.brain4_ranked_buy_window` is no longer an input.

## Purpose

The solar-sufficiency shadow estimates risk and recommends a bounded amount of
insurance energy. This decision shadow answers the next, deliberately separate
question:

> If that recommendation were an approved policy, exactly when would it charge,
> how much grid and stored energy would it add, and what SoC would it target?

It makes the policy replayable and auditable while keeping live authority in a
small, independently bounded request surface. `status: would_charge` and
`would_charge_now: true` remain engine diagnostics; only the canary request
binary can feed Brain4.

## Authority and single-writer structure

| Component | Role | Mutation authority |
|---|---|---|
| `config/scripts/brain4_insurance_decision_shadow.py` | SELECTs Recorder state/history, restores the latch and builds a ranked plan | none; emits JSON to stdout only |
| `config/packages/brain4_insurance_decision_shadow.yaml` | command-line sensor, explicit enable/limit helpers and fail-closed request binary | no automation, action, service or actuator target |
| `sensor.brain4_insurance_decision_shadow` | presents persistent policy evidence | canary request and scorecard |
| `binary_sensor.brain4_insurance_canary_charge_request` | applies independent live gates | twin Brain4 decision/reason templates only |
| `config/packages/brain4_shadow.yaml` | consumes request as one decision branch | emits `Force Charge`; does not write inverter |
| `config/packages/brain4_apply.yaml` | retains normal arm/fresh/manual/site-cap enforcement | sole `select.fox_work_mode` writer |

The Python process has no HA token. It cannot call a service or write a helper,
Recorder table, custom table, config file or `.storage`. It does not reference
`select.fox_work_mode` or `number.eva_charge_current`.

The Python process has no mutation authority. The package helpers are
configuration inputs only; no automation in this package writes them or an
actuator.

Standing checks:

```bash
grep -R -n "sensor.brain4_insurance_decision_shadow" \
  /config/automations.yaml /config/packages/*.yaml /config/scripts/*.py \
  | grep -vE 'brain4_insurance_decision_shadow|brain4_shadow|brain4_shadow_scorecard'

grep -R -n -E \
  "select\.fox_work_mode|number\.eva_charge_current|select_option|set_value|service:|action:" \
  /config/packages/brain4_insurance_decision_shadow.yaml \
  /config/scripts/brain4_insurance_decision_shadow.py
```

The first may show only the approved Brain4 decision/reason consumer. The second
must contain no executable action or service path. A separate writer audit must
still find only `brain4_apply.yaml` for `select.fox_work_mode`.

## Inputs and freshness

The policy reads recorded states for:

- `sensor.brain4_solar_sufficiency_shadow`: risk, confidence, recommendation,
  target, daylight endpoint and source battery context;
- `sensor.brain4_ranked_shadow`: exact ranked future schedule/status;
- `sensor.brain4_fast_soc_kwh`, capacity and RTE: re-bound the plan against the
  latest battery, rather than blindly applying an older source recommendation;
- `input_number.brain4_buy_limit`: eligible price ceiling; and
- `number.fox_force_charge_power`: observed power used only to calculate
  duration and slot capacity. The shadow never writes this number.

The risk source must be no older than 30 minutes, error-free and `medium` or
`high` confidence. Ranked state must be `ok`, no older than 3 minutes, and fast battery
energy no older than 15 minutes. Bad data forces `would_charge_now: false`. If a
latch already exists it is retained as `invalid_hold` for audit continuity, but
cannot authorize even a counterfactual charge until inputs recover.

## Persistence and hysteresis

Recorder is the persistence store: the engine SELECTs its own latest recorded
attributes and restores `latched` only when its `decision_date` is the current
Brisbane date. It creates no mutable HA helper. This preserves a latch across a
same-day reload/restart but prevents yesterday's risk from arming tomorrow.

| Transition | Requirement |
|---|---|
| Enter | two consecutive healthy scans; daylight; risk >=40%; recommendation >=1.0 kWh; target not reached |
| Hold | once latched, risk between release and entry thresholds retains the latch |
| Release | two consecutive healthy scans with risk <=20%, recommendation <=0.5 kWh, or target reached |
| Invalid | preserve prior latch label, but force no proposal/current decision |

The sensor publishes previous/current latch, transition label, both consecutive
scan counts and all thresholds. A restart therefore does not silently reset an
active observation, assuming retained Recorder history is available.

## Energy and ranked-price plan

The source recommendation is re-bounded every scan:

```text
target_grid_need = max(target_soc * capacity - current_battery, 0) / RTE
proposed_grid_kwh = min(source_recommendation, target_grid_need, 15 kWh)
```

This prevents a recommendation calculated 15 minutes earlier from overfilling a
battery that has since gained solar energy. `proposed_target_soc_pct` is derived
back from the bounded grid energy; it cannot exceed the source target.

Eligible ranked slots must:

1. be present in the exact `buy.schedule` from `sensor.brain4_ranked_shadow`;
2. cost no more than `brain4_buy_limit`;
3. overlap today's 09:00-16:00 insurance window; and
4. end no later than the usable daylight endpoint.

Candidates are ordered by price and then time. The cheapest slots are allocated
until proposed grid kWh is covered. A current interval contributes only its
remaining minutes. Output is displayed chronologically, while every row retains
its `price_rank`, planned kWh/minutes, price and exact proposed start/end.
Regression coverage includes a five-minute exact interval and proves its
capacity is not inflated to 30 minutes.

Important outputs:

- `proposed_grid_kwh`, `proposed_battery_gain_kwh`,
  `proposed_target_soc_pct`: physical policy request;
- `planned_grid_kwh`, `uncovered_grid_kwh`, `selected_slots`: what the currently
  exposed ranked window can schedule;
- `charge_power_kw`, `required_charge_minutes`, `estimated_cost_aud`;
- `next_charge_start`, `last_charge_end`; and
- `would_charge_now`: true only when healthy, latched, below target, and inside a
  selected slot.

## Status meanings

| State | Meaning |
|---|---|
| `invalid` / `invalid_hold` | required input is missing/stale/erroring; no proposed current action |
| `monitoring` | healthy but entry threshold is not active |
| `arming` | first qualifying scan observed; persistence not yet met |
| `target_reached` | no further energy is proposed |
| `no_ranked_capacity` | latched need exists, but no eligible slot is available |
| `waiting_ranked_buy_partial_plan` | some, not all, requested energy fits exposed slots |
| `waiting_ranked_buy` | full plan exists and its selected time has not arrived |
| `would_charge` | counterfactually inside a selected charge interval |

## Guarded live request

The engine plan is intentionally not itself the actuator condition. The request
binary independently checks:

```text
enabled
AND inputs_healthy AND latched AND confidence >= medium
AND proposed_grid_kwh >= 0.1
AND exact ranked freshness binary is on
AND now inside insurance start/end
AND current price <= canary price ceiling
AND fast SoC < min(proposed target, canary max target) - 0.5%
```

The 0.5% margin prevents boundary chatter. The model's target can always lower
the canary target; the canary cap can never raise it. Brain4 checks its normal
armed and operational-freshness gates before this branch. Apply then rechecks
its independent battery-aware 14 kW site budget, less the separate 1 kW safety
margin, before any inverter write.

The EV gets 12 A while laundry is `Idle`, 6 A while `Active`, and 0 A while
`Heavy` or invalid. This is a priority allocation inside the shared site cap:
EV/house demand is measured as site base load and only remaining headroom is
offered to Fox Force Charge. The 55% helper caps this insurance request only.
If the EV remains physically drawing at <=6c after the house reaches that
target, the existing `EV_PROTECT_GRID_FEED` decision may independently retain
Force Charge to prevent Self Use from draining the house battery into the car.
That separate branch can raise house SoC above the insurance target; it remains
bounded by its existing hysteresis plus the site and EV-current caps.

## Historical pre-canary evidence (2026-07-23)

At 10:46 AEST on 2026-07-23, before installing the package, the exact candidate
script was streamed into the HA core container and run against live Recorder:

- source healthy, `medium`, age 14.7 minutes, risk 71.9%;
- two consecutive entry scans, so transition `entered` and latch true;
- source recommendation 15.0 kWh / target 69.2%;
- current battery 16.64 kWh / 41.6%, so the latest-energy cap reduced the plan to
  12.545 grid kWh and 11.040 stored kWh;
- observed charge power 8.0 kW, requiring 94.1 minutes;
- four 3c/kWh ranked intervals selected from 11:15 through 13:04, estimated
  energy cost $0.376; and
- `status: waiting_ranked_buy`, `would_charge_now: false`, `error: null`.

This proved the original policy could render from live evidence. Its old ranked
timing was later superseded by the exact engine.

## First installed evidence

After `check_config` passed and `command_line` alone was reloaded, the first live
entity row at 10:50 AEST was healthy and latched. A second narrow reload at 10:51
read that row back as `previous_latched: true`, transition `held`, demonstrating
Recorder-backed persistence across entity reload. Updated evidence produced:

- risk 56.8%, source confidence `medium`, all input-age checks healthy;
- 14.907 proposed/planned grid kWh at 7.8 kW, 13.118 stored kWh;
- four 3c/kWh slots from 12:00 to 13:54, target 76.5% SoC;
- `waiting_ranked_buy`, `would_charge_now: false`, `error: null`; and
- unified scorecard health 6/6 after the new row became visible.

At verification time `select.fox_work_mode` was already `Force Charge`, but its
audited transition occurred at 10:25—25 minutes before this sensor existed. The
shadow therefore did not and structurally could not cause it.

The final hardening added the Brisbane `decision_date` scope. The first reload
correctly refused to inherit earlier undated rows and returned `arming` with no
proposal. Two normal source-only updates then gave two consecutive qualifying
rows and transition `entered`; a subsequent decision-only update restored the
new dated latch as `previous_latched: true`, transition `held`. Final evidence
was a 14.982 kWh plan to 79.2% SoC, `would_charge_now: false`, `error: null`, with
scorecard health still 6/6.

## Validation and operation

Run the pure tests:

```bash
python3 -m unittest \
  docs/brain_v4/Ground-Up-Model/tests/test_brain4_insurance_decision_shadow.py
```

They cover same-day-only latch restoration, two-scan entry/release, invalid
latch hold, target/headroom and global energy caps, cheapest-not-earliest
selection, partial current-slot capacity, exact five-minute duration and the
insurance-window boundary. After `check_config`, reload helpers, command-line
and templates narrowly. Verify a current timestamp, `error: null`,
`ranked_engine_status: ok`, `feeds_brain4_decisions: true`, the request's
`block_reason`, and both single-writer audits.

Keep collecting outcome evidence even though the bounded canary is live: score
prevented shortfall, unnecessary buys, later spill/export, missed-cheaper-slot
regret, total cost, delivered battery/EV kWh and added mode starts. Do not widen
the 3c/55% limits from scorecard maturity alone.

## Rollback

First turn `input_boolean.brain4_insurance_canary_enabled` off and verify the
request is off. Brain4 should immediately recompute its normal decision; if the
mode does not follow, select/verify `Self Use` and set manual `Hold`. Only then
restore the package/script, validate and narrowly reload command-line/templates.
The prior Recorder rows remain audit evidence and must not be deleted or edited
through `.storage`.
