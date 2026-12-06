# EV Reserve-Recovery Shadow — Design and Readiness Audit

**Status:** isolated observation shadow deployed 2026-07-23. The entity, package,
SELECT-only script, oracle tests and replay harness are live/version controlled.
No helper, automation, live-control consumer, Tesla command or inverter command
was added. The unified scorecard is the sole general observability consumer.

**Live shadow:** `sensor.ev_reserve_recovery_shadow`

## 1. Decision being designed

The current EV controller treats `ev_minimum_reserve_soc` (55%) as an immediate
12 A override and keeps the ordinary target at 80%. That is too eager and too
blunt. The proposed policy separates three different reasons to charge:

| Reason | Entry | Target | Price/time policy |
|---|---:|---:|---|
| ordinary opportunity | car below 80% | 80% | measured solar surplus or genuinely cheap grid (currently <=6c/kWh) |
| reserve recovery | two healthy SoC observations at or below 35% | 50% | cheapest sufficient intervals, normally 21:00-06:00 |
| anti-stranding emergency | SoC at or below 20% | 25% initially | may start immediately; after 25%, return to ranked recovery |
| explicit trip | manual/calendar trip | existing trip target, normally 100% | separate deadline-aware policy |

The recovery entitlement ends at 50%. It must not itself authorise 50% -> 80%.
The independent ordinary-opportunity branch may later continue toward 80% if
measured solar surplus or the existing <=6c/kWh rule qualifies. This semantic
must be reviewed explicitly before any cutover.

The 20%/25% emergency tier is a proposed conservative default, not a live
setting. It prevents a price optimiser from turning anti-stranding protection
into "wait indefinitely", while avoiding an expensive immediate charge all the
way to 50%.

## 2. Why 35% -> 50% is a reasonable first shadow

Recorder analysis over the retained 30 days found:

- 29 genuine home plug arrivals;
- 2 arrivals at or below 35% (about 7%), at 32% and 35%;
- 7 arrivals at or below the current 55% threshold (about 24%);
- minimum observed SoC 32%, with recorded range about 131 km at 32% and
  142 km at 35%; and
- the routine range buffer is 75 km.

This means 35% remains materially above the normal 75 km buffer on the observed
car, while avoiding most of the unnecessary interventions caused by 55%.
It is still a policy assumption: replay must score missed driving need, not just
energy cost.

With the current 70 kWh pack estimate:

```text
stored gain, 35% -> 50% = 10.5 kWh
grid energy at 90% charge efficiency = about 11.7 kWh
```

Duration must not be hard-coded. At 12 A, the observed voltage range and charger
behaviour imply roughly 4.2-5.1 hours for this recovery. The planner must use a
conservative rolling delivered-power estimate. It must not trust
`sensor.eva_charger_voltage` blindly: that entity read an impossible 2 V during
the 2026-07-23 audit. TeslaMate charger voltage is now exposed separately as
`sensor.eva_teslamate_charger_voltage`, but it remains a new live diagnostic
with no historical planning soak. The initial fail-closed planning fallback
should therefore remain 2.3 kW, not the 2.76 kW nominal result of 230 V x 12 A.

## 3. Historical price evidence

Duration-weighted Recorder analysis over 30 days found:

| Local window | Mean import price | Time <=6c | Time <=10c |
|---|---:|---:|---:|
| 00:00-06:00 | 17.64c/kWh | 0% | 0% |
| 06:00-16:00 | 12.33c/kWh | 16.4% | 38.4% |
| 16:00-21:00 | 36.23c/kWh | 0% | 0% |
| 21:00-24:00 | 19.33c/kWh | 0% | 0% |

The absolute 6c rule therefore cannot be the reserve-recovery rule: it occurred
for zero retained overnight time.

For an illustrative 4h15 requirement within 21:00-06:00, the cheapest selected
intervals averaged 17.08c/kWh. An 18c ceiling covered 21/30 nights, 20c covered
29/30, and 21c covered 30/30. A representative 35% -> 50% recovery was about
$1.99 in ranked overnight energy versus $4.23 at the observed evening-peak
average, a saving of about $2.23 per event.

Those coverage percentages are not yet the live policy because the conservative
2.3 kW fallback can require closer to five hours. The shadow must recompute
coverage for its own required duration and publish uncovered minutes. Suggested
initial tiers are:

- preferred ceiling: 20c/kWh;
- historical soft fallback: 21c/kWh when required to meet 06:00;
- absolute non-emergency recovery ceiling: 25c/kWh; and
- no ordinary recovery in 16:00-21:00, regardless of forecast rank.

All thresholds are EV-specific. `brain4_buy_limit` currently serves several
house-battery purposes and must not silently become the EV recovery ceiling.

## 4. What can be reused

| Existing component | Reuse | Boundary |
|---|---|---|
| `sensor.brain4_price_likelihood_shadow` | context and calibration pattern | It predicts at least one <=10c slot in the next 24 h, not enough cheap minutes in 21:00-06:00. It is `building`, with 6 calibration days and 2 completed price outcomes at audit time. It cannot authorise charging. |
| Amber live forecast/history | yes | Normalise real interval start/end/duration first. |
| `brain4_insurance_decision_shadow.py` | persistence, two-scan latch, freshness and bounded-plan patterns | Its current ranked-slot parser inherits invalid 30-minute timing assumptions. Copy the pattern, not its slot input. |
| `sensor.brain4_ranked_buy_window` | comparison diagnostic only | Do not use as the recovery schedule source; see blocker R1. |
| fused EV plug and SoC sensors | yes | Retain TeslaMate liveness and freshness gates. |
| 0-12 A writer | possible future actuator | Not until target semantics, source coordination, laundry gating and site-power arbitration are separately approved. |
| `brain4_max_grid_draw_kw` | future site budget | Commissioned at 14 kW on 2026-07-24 after photographs confirmed a single-phase C63 main grid breaker and the Fox Australian 63 A / 14.5 kVA AC-input rating. The separate 1 kW margin leaves a nominal 13 kW control target. |

The shared price model should evolve to publish a reusable market-intelligence
contract, for example:

- probability of at least `required_minutes` at/below each price ceiling in a
  named local window;
- expected cheapest-duration-weighted price;
- forecast coverage through the deadline;
- forecast-vs-history confidence; and
- observed calibration/regret.

Until that exists and matures, the EV shadow should calculate those
recovery-specific metrics itself from the same raw forecast/history and expose
the shared price shadow only as context.

## 5. Critical readiness blockers found on 2026-07-23

### R1 — the current ranked-buy timestamps and durations are not trustworthy

Live `sensor.amber_general_forecast` exposes explicit `start_time`, `end_time`
and `duration`. Near-term rows were 5 minutes and later rows 30 minutes.
`nem_date` matched the interval **end**. The current ranked template instead:

1. treats `nem_date` as the start;
2. always adds 30 minutes;
3. drops the real duration; and
4. selects only six nominal slots.

Recorder contained 3,195 ranked-window rows with
`in_buy_window: false`, 63 without the attribute, and **zero true rows** in the
retained 30 days. Therefore:

- the live Brain4 ranked-buy branches have no demonstrated active interval;
- the solar sufficiency `insurance_action` can remain stuck at
  `wait_for_ranked_buy`;
- the insurance decision shadow's displayed start/end and schedulable kWh are
  shifted/overstated; and
- no new EV planner may consume this entity directly.

The recovery shadow must parse `start_time` and `end_time`, use `duration` only
as a validated fallback, convert to Brisbane time, clip the current interval,
deduplicate overlaps, reject gaps/negative durations and retain exact seconds.

### R2 — the promoted EV law dropped the laundry safety gate

The EV modulation design says laundry de-rating remains. The promoted
`sensor.ev_shadow_target_amps` contains no laundry input.

At 15:40 AEST during this audit:

- `sensor.ev_laundry_circuit_status = Heavy`;
- laundry measured about 1,839 W / 8.28 A;
- the legacy recommendation said `Pause - laundry heavy`;
- the promoted reserve override requested 12 A; and
- TeslaMate measured the car drawing 12 A.

The new dedicated circuit has been ordered, not documented as commissioned.
Until commissioning is explicitly recorded, the recovery shadow must display
`circuit_blocked` for Heavy and apply the existing Active de-rate. A later
dedicated-circuit flag may retire this gate only through a separate approved
change. This is also an existing-live control gap, not merely a future concern.

### R3 — amperage does not identify the energy source

In FoxESS `Self Use`, EV draw can come from the house battery. In `Force Charge`,
the grid serves the car but also charges the house battery. A 16-20c EV schedule
cannot safely feed only the amperage writer.

Future actuation needs a site coordinator that:

- requests the correct inverter posture through Brain4's sole writer;
- accounts for base house load, EV draw and Fox force-charge power together;
- respects the existing grid-draw budget;
- de-rates inverter charge before curtailing required EV recovery where policy
  says the EV has priority;
- reacts to an EV current change without waiting only for a five-minute
  backstop; and
- verifies actual grid import and battery direction.

The recovery shadow should publish:
`required_source`, `required_work_mode`, `projected_ev_kw`,
`projected_site_import_kw`, `site_headroom_kw`, and
`source_coordination_ready`. It must set `would_charge_now: false` when the
selected energy source cannot be proven.

### R4 — target and reservation semantics are still fixed at 80%

Three template helpers remain UI/config-entry backed:
`sensor.ev_smart_target_soc`, `sensor.ev_recommended_charge_current`, and
`sensor.ev_charge_reason`. They must not be edited through `.storage`.

At the original audit, the UI-created expected-top-up helper used raw Fleet
SoC/range and the fixed 80% target, then automation `1778457788438` copied the
result into `input_number.arb_ev_expected_kwh_today`; the helper also read that
same input as a floor. At 43% both values were 25.9 kWh and could self-latch.

On 2026-07-23 `sensor.ev_smart_expected_topup_kwh` was re-homed to
`ev_charge_guard.yaml` after an isolated live shadow. It now uses fused SoC and
current target/reserve/range inputs, excludes the compatibility register from
its state, and writes that register one-way. The verified post-cutover value was
16.8 kWh at 56% to the still-fixed 80% target. This removes the feedback defect;
it does not create branch-aware recovery targets.

Changing only `ev_minimum_reserve_soc` to 35% would still immediately charge to
80%. Changing only `ev_normal_target_soc` to 50% would incorrectly cap solar and
genuinely cheap opportunity charging. A future cutover needs one versioned,
branch-aware target contract and an atomic consumer migration covering:

- `ev_modulation_shadow.yaml`;
- car charge-limit sync in `ev_charge_guard.yaml`;
- expected top-up and arbitrage EV reservation;
- all four EV target consumers in `brain4_shadow.yaml`;
- legacy diagnostics/dashboard cards; and
- the single current writer.

The shadow must publish separate `recovery_target_soc`,
`opportunity_target_soc`, `effective_policy_target_soc`,
`recovery_grid_kwh`, and `ordinary_opportunity_kwh`. It must feed none of those
live consumers.

### R5 — no trustworthy ordinary departure deadline exists

`input_datetime.ev_calendar_trip_start` still held 2026-05-20 while the trip
boolean was off. That is harmless to the current trip target but cannot be used
as an everyday ready-by time.

The initial recovery shadow should use a versioned default 06:00 ready-by
deadline and report `deadline_source: default`. A valid active trip may replace
it. Missing or stale departure data must never be silently treated as a current
deadline.

### R6 — the 12 A command is a software ceiling, not a circuit breaker

`number.eva_charge_current` still advertises a runtime maximum of 16 A and the
Tesla has reset its request to 16 A on unplug. The existing writer clamps to
12 A after a valid home plug event, but does not command an unplugged or
TeslaMate-unavailable car. Any future planner retains the double software clamp,
event triggers and measured-current divergence checks. Electrical protection
must remain physical.

### R7 — current observation maturity is insufficient for cutover

At the audit:

- price shadow confidence was `building`;
- forecast calibration depth was 6 days;
- the scorecard had 2 completed load and 2 completed price outcomes;
- solar archive depth was 3 target days; and
- the EV clean post-cutover soak had only just restarted.

The shadow itself can be deployed after code/test review because it is inert.
These maturity blockers prohibit a live consumer.

## 6. Deployed isolated implementation

Deployed/version-controlled surfaces:

```text
/config/scripts/ev_reserve_recovery_shadow.py
/config/packages/ev_reserve_recovery_shadow.yaml
sensor.ev_reserve_recovery_shadow
docs/brain_v4/Ground-Up-Model/tests/test_ev_reserve_recovery_shadow.py
scripts/ev_reserve_recovery_replay.py
```

The package contains one `command_line` sensor on a 15-minute cadence and
no automation, action, target, shell command or helper. The Python process:

- has no HA token;
- runs SELECT-only queries against Recorder;
- reads its previous recorded attributes for persistence;
- emits JSON to stdout only; and
- contains no reference to `select.fox_work_mode`,
  `number.eva_charge_current`, `number.fox_force_charge_power` or any service
  endpoint.

No mutable helper is required for the observation-only latch. For eventual live
control, use version-controlled helpers without `initial:` plus persisted
timestamps/state; do not depend on automation `for:` timers surviving restart.

## 7. State machine and hysteresis

Deployed policy revision: `ev-recovery-v1`.

| State | Meaning |
|---|---|
| `invalid` / `invalid_hold` | required input missing, stale or contradictory; never propose current |
| `monitoring` | valid SoC above 35%, no recovery latch |
| `arming` | first valid observation at/below 35% |
| `latched_waiting_vehicle` | recovery persists but car is not safely home/plugged |
| `latched_waiting_forecast` | forecast does not yet cover enough of the recovery horizon |
| `latched_waiting_price` | valid plan exists, selected interval has not arrived |
| `would_recover` | counterfactually inside a selected, source-feasible interval |
| `emergency_would_charge` | SoC <=20%; immediate counterfactual charge only to 25% |
| `target_reached` | SoC >=50%; recovery entitlement released |
| `deadline_uncovered` | even allowed intervals cannot supply the required energy |
| `circuit_blocked` | pre-commissioning laundry/current gate blocks positive current |

Transitions:

- enter recovery after two consecutive healthy scans at/below 35%;
- retain the latch through 35-50%, restarts, temporary unavailability and
  unplug/away periods;
- release after two consecutive healthy scans at/above 50%;
- scope restored state by `policy_revision` and a unique recovery episode, not
  by calendar date, because an EV recovery can legitimately cross midnight;
- never let invalid data enter or release the latch; and
- invalidate a restored plan when deadline, vehicle episode, target or policy
  revision changes.

The shadow must preserve the prior latch label during invalid input but force
`would_charge_now: false`, following the insurance-shadow pattern.

## 8. Exact ranked-price algorithm

1. Determine the active recovery window:
   - before 06:00: now through today's 06:00;
   - 06:00-21:00: today's 21:00 through tomorrow 06:00;
   - after 21:00: now through tomorrow 06:00.
2. Compute stored and grid kWh to 50%, capped at zero and pack capacity.
3. Derive conservative charge power from recent physical 12 A sessions; use
   2.3 kW when evidence is absent/stale.
4. Add a 15-minute delivery/renegotiation reserve and compute latest start.
5. Parse exact Amber interval boundaries and intersect them with the window.
6. Reject intervals above the active ceiling and all 16:00-21:00 intervals for
   ordinary recovery.
7. Rank by price, then earlier time; select enough exact minutes to cover the
   request.
8. Present selected rows chronologically, preserving price rank, exact
   start/end, planned minutes/kWh and forecast source age.
9. Replan before start only when the new plan still meets the deadline and
   materially improves expected cost. Once a segment begins, hold it through a
   minimum dwell unless target, hard ceiling, source, circuit or freshness
   safety requires release.
10. Publish partial capacity and `latest_start_at`; never convert missing
    capacity into an optimistic full plan.

Statistical likelihood may justify waiting while the full curve has not arrived,
but it cannot override latest start. When forecast coverage is short, publish
the assumed probability and confidence separately from the deterministic
selected intervals.

## 9. Required output contract

At minimum:

- identity: `generated_at`, `policy_revision`, `shadow_only`,
  `feeds_ev_control: false`, `actuation_path: none`;
- latch: prior/current latch, transition, episode, entry/release scan counts;
- inputs: fused SoC/plug source and ages, home status, trip state/deadline,
  circuit status, price/forecast ages and confidence;
- energy: pack capacity, entry SoC, current SoC, target SoC, stored/grid kWh,
  efficiency, planning power and required minutes;
- schedule: window/deadline/latest start, selected exact intervals, planned and
  uncovered kWh/minutes, estimated cost, alternative ceiling cost/regret;
- source/site: required source/mode, grid headroom, projected import and
  coordination readiness;
- decision: status, `would_charge_now`, `would_command_amps` (0-12,
  counterfactual only), and explicit blocking reasons; and
- comparison: legacy ranked-window slots/timing divergence and price-shadow
  probability/confidence.

## 10. Shadow deployment gate — PASSED 2026-07-23

1. The pure oracle suite passes 39 checks for mixed 5/30-minute rows,
   `nem_date` end semantics, timezone conversion, overlaps, gaps, clipping,
   exact energy, restart/midnight restoration, two-scan entry/release, invalid
   hold, revision invalidation and unplug/replug.
2. Adversarial coverage includes truncated price horizons, current-price
   disagreement, hard-price hysteresis bypass, SoC unavailable, TeslaMate down,
   raw/fused disagreement, laundry Heavy/Active, stale location, car-limit
   mismatch, 16 A renegotiation and source coordination.
3. The SELECT-only replay made zero writes and scored 30 complete price nights:
   target success 30/30; 28 preferred-tier and 2 soft-tier nights; median
   realised cost AUD 2.04; median missed-cheaper regret AUD 0.042; no uncovered
   low-SoC arrival. Actual price exceeded the selected forecast ceiling on
   10 nights, which is now a live-soak calibration item.
4. The arrival replay found 32 plug events and 2 at/below 35%: 32% on
   2026-07-11 (14.0 kWh grid planned) and 35% on 2026-07-12
   (11.667 kWh grid planned). The second car departed at 14:34, before the
   planned overnight completion. This is a promotion blocker requiring a
   trustworthy departure deadline.
5. Structural greps initially found only the script's own entity identity
   constant, no actuator/service strings and no Lovelace consumer. From
   2026-07-23 20:53 the unified scorecard is the one expected analytical
   consumer; no live-control consumer exists. Positive controls still find the
   live Brain4 actuator surface.
6. The live configuration validated, only `command_line` was reloaded and the
   new entity had no matching system/error log entries.

First live state at 20:29 AEST: `target_reached`, car 56%, recovery
stored/grid kWh both zero, persistence `restored`, inputs healthy and no error.
The ordinary 80% opportunity remained separately visible as 16.8 kWh
stored/18.667 kWh grid. Source coordination was deliberately false, leaving
`source_coordination_not_ready` as the blocker and forcing
`would_charge_now=false`, `would_command_amps=0`.

## 11. Live promotion gate

No automatic promotion is planned. A later proposal needs:

- a trustworthy departure/deadline source and replay of early-departure cases;
- continued exact-interval planning; repair/promotion of the separate Brain4
  ranked engine is not a prerequisite for shadow observation but is required
  before shared scheduling infrastructure;
- dedicated circuit commissioning or preserved laundry gating;
- at least 30 price calibration/outcome days and a clean EV modulation soak;
- a trusted branch-aware target/top-up contract in version control;
- site/inverter source coordination with measured import and battery-direction
  verification;
- a guarded canary that remains behind existing armed/fresh/manual gates;
- independent 12 A and cumulative-kWh caps;
- a tested rollback that returns EV current to 0 without using
  `switch.eva_charge`; and
- Rich's explicit cutover approval.

Until then, leave the deployed replayable shadow isolated. It is evidence for a
future design, not a new input to the current live EV law.
