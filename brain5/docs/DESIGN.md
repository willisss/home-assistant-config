# Brain v5 independent shadow design and frozen interface

Baseline frozen: 2026-11-13 AEST, before v5 model-history collection.
Owner: Rich. Delivery: [Story 459](https://dev.azure.com/willisss/Home%20Assistant/_workitems/edit/459)
under [Feature 448](https://dev.azure.com/willisss/Home%20Assistant/_workitems/edit/448).

Rich delegated autonomous completion of design, implementation and independent
shadow installation. This supersedes the earlier drafting-only/handoff gates.
The earlier requirements/outline remain provenance. Defaults below are delegated
shadow design choices, not permission to change physical operating settings.

## Scope and independence

Deliver one local managed Home Assistant app, `local_brain5_shadow`. It owns its
Python standard-library code, options, `/data` runtime files, history/profile,
forecast archive, planner and ingress status page. No Core YAML/package edit,
restart, MQTT setup, SQL credential or predecessor file is needed.

The runtime only GETs explicitly allowed raw integration states and two raw
power histories through the documented Core API proxy. No service call, state
write, device protocol, actuator adapter or shell execution exists in the app.
The Supervisor supplies its token at runtime; it is never logged or persisted by
the app. Core proxy permission is administratively broad; application-level
GET/endpoint restrictions and no device mounts reduce accidental capabilities,
but do not constitute a read-only HA account or an OS sandbox for a compromised
process. Ingress is the only UI route; no host port or config mount is exposed.

Runtime forbidden dependencies: any `brain4_*`, `arb_*` or legacy `ev_*` derived
entity, previous package, helper, state file, model engine, database table or
Python import. Raw Tesla entities named `eva_*` and the integration-provided
TeslaMate health binary are shared external inputs. Raw FoxESS, Amber, Solcast
and laundry power/current integrations are also retained shared infrastructure.
An independence test supplies *only* the allowed raw inputs. Static checks
ensure deployment/runtime source does not acquire a predecessor dependency.

## Objective, dispatch and baseline

Optimise forecast grid cashflow in AUD, `import_kWh*buy - export_kWh*credit`.
Prices are total HA Amber AUD/kWh, with positive export credit meaning revenue.
Do not add network rewards/charges to these prices. Fixed fees and credit expiry
are reported as outside the controllable comparison and cancel between runs.

Dynamic programming solves a bounded finite-horizon battery inventory model.
Each edge specifies one signed battery energy change, one signed net grid flow
and allowed PV curtailment. Charging and discharging, or importing and exporting,
cannot occur simultaneously in one interval. Charge/discharge efficiencies are
each `sqrt(0.88)`. The state grid is 0.25 kWh plus exact initial, floor/ceiling
and all self-consumption-baseline states. The optimiser therefore includes the
baseline path; its predicted cost must never exceed that feasible baseline.
Tie breaks minimise battery throughput; there is no imposed wear-price penalty.

PV used, battery AC flow and load must satisfy the same AC-equivalent balance,
9.9 kW net inverter output, 9.9 kW battery charge/discharge, 13 kW grid import
and 5 kW grid export planning ceilings. The export ceiling is a conservative
shadow choice, not verification of a network export agreement. Future actuation
requires independently commissioned limits and hybrid-inverter validation.

The self-consumption baseline serves demand from PV, charges from surplus PV,
discharges to serve demand above reserve and uses grid for the rest. It never
deliberately grid-charges or exports battery energy. Negative-price surplus PV
may be curtailed. Both plans use identical load, EV-service envelope and initial
energy. The optimised terminal energy must equal the baseline terminal energy;
the optimiser cannot fund apparent savings by liquidating inventory. This is
forecast conditional benefit, never a realised-savings or annual-savings claim.

Below-reserve start (v0.1.2). Overnight drain can leave the battery at or under
the reserve floor; that is an operating state, not invalid input. Both plans
start from the measured (uncertainty-adjusted, clamped at zero) inventory and
apply one rule that depends only on current inventory: at or above the floor
the floor holds; below it the battery may not discharge, so the minimum ratchets
up as it recovers and cannot fall back under the floor once regained. Charging
from PV or grid is allowed. Results report `start_below_reserve` and
`reserve_recovered_ts` (end of the first interval back at the floor, or null if
not reached within the horizon). Only physically impossible inventory (non-finite,
negative, above ceiling) or a ceiling below the floor remains invalid. Before
v0.1.2 any SoC within the 1% uncertainty margin of the reserve (including
exactly 10%) was refused as `battery_outside_policy_envelope`.

## Settings and conservative modelling choices

| Setting | Frozen shadow default / rationale |
| --- | --- |
| House battery | Nominal 40.32 kWh; 10% minimum; 100% planning maximum bounded by raw equipment maximum |
| Floor | Higher of 10% policy and raw on-grid hardware floor; no emergency exception |
| Inventory | Raw integer Fox SoC with 1 percentage point deducted for uncertainty; no inherited fast-SoC/counter correction |
| Model grid | 0.25 kWh; deterministic optimum on that finite grid, not a continuous optimality claim |
| Horizon | Contiguous common price/solar coverage, at least 6 hours, at most 24 hours; no price extrapolation |
| Central solar/load | Solcast P50 power × interval hours; independent house-load median profile |
| Stress view | Solcast lower estimate and house-load P90; reported separately, never called calibrated probability |
| EV policy snapshot | Current live target 100%, minimum reserve 55%, cheap grid 0.06 AUD/kWh, override/trip default false, spill 95%, 0.20 charge-mode price ceiling, 6 A laundry derate; runtime hardware maximum read independently |
| EV planning | Fixed service envelope shared by baseline and optimiser, from raw plug/SoC and own settings; upper demand from cheap/grid-protect/solar opportunities; no new departure time assumed |
| EV authority | Current live guard unchanged. Independent policy mirror emits advice only. Mode-dependent EV/load coupling and future trip/calendar ownership are explicit live-promotion blockers |
| Schedule | Replan every 60 seconds; last result expires at min(current price interval end, generation + 120 seconds) |
| Stop | Disable app option or stop this app only; no physical stop command needed |
| Restart | Reconstruct from raw inputs; no stale plan replay; no actuator arming mechanism exists |

Nominal capacity, losses, demand uncertainty and the AC-equivalent inverter
model are explicit modelling assumptions. A mature shadow does not authorise
actuation. Before live promotion, calibrate inventory/energy accounting,
equipment behaviour, risk policy, EV-service equivalence, limits and handover.

## Frozen raw input contract

All reads allow only the IDs in `sources.py`. Only state, relevant numeric
attributes/curves and timestamps are retained; location coordinates, tokens and
unrelated entity attributes are discarded. Valid numbers must be finite.

| Signal | Exact source | Units, validity and failure |
| --- | --- | --- |
| Current prices | `sensor.amber_general_price`, `sensor.amber_feed_in_price` | AUD/kWh; finite, exact current delivery containment and state age <=420 s; otherwise invalid. Amended 2026-11-14 (Task 472, v0.1.1) from 180 s: Amber reports once per five-minute interval, so 180 s invalidated about a third of cycles. Containment is the test that the price belongs to the interval being delivered |
| Price outlook | `sensor.amber_general_forecast`, `sensor.amber_feed_in_forecast` | `forecasts` entries with `per_kwh`, explicit start/end and 5/30 minute duration; source age <=900 s; gaps/conflicting overlaps invalidate |
| Solar outlook | `sensor.solcast_pv_forecast_forecast_today`, `sensor.solcast_pv_forecast_forecast_tomorrow` | `detailedForecast` half-hour `pv_estimate`/`pv_estimate10` are kW; `dataCorrect` required, state age <=24 h; reject negative/nonfinite values or uncovered delivery |
| Battery | `sensor.fox_battery_soc`, `number.fox_min_soc_on_grid`, `number.fox_max_soc` | Percent; SoC 0–100, source age <=6 h because raw value is coarse/change-driven; hardware floor/ceiling numeric coherent settings, not fast telemetry |
| Physical demand | `sensor.fox_load_power` | Native kW, >=0, <=30; current age <=180 s; use for independent house profile and current first-slot reconciliation |
| EV actual load | `sensor.eva_teslamate_charger_power` | kW, 0–25; paired native load minus EV, clipped at zero; retained zero may be old; invalid history is omitted, not zero-filled |
| Fleet EV | `sensor.eva_battery_level`, `binary_sensor.eva_charge_cable`, `device_tracker.eva_location` | 0–100%, on/off, home/not-home state only; fleet source age <=1800 s |
| TeslaMate EV | `sensor.eva_teslamate_battery_level`, `binary_sensor.eva_teslamate_plugged_in`, `binary_sensor.teslamate_running` | Retained values trusted only with health on; disagreement on plug uses healthy TeslaMate; no precise location stored |
| EV equipment | `number.eva_charge_current` | Its `max` attribute is the current hardware maximum; positive and <=80 A required; unknown does not become an old 12/32 A constant |
| Laundry | `sensor.power_gpo_laundry`, `sensor.current_gpo_laundry` | W/A, valid finite values; own thresholds 300 W active, 1800 W or 8 A heavy; missing inputs block positive EV advice |
| Physical-outcome evidence | Native `sensor.fox_pv1_power` through `sensor.fox_pv4_power`, `sensor.fox_grid_consumption`, `sensor.fox_feed_in`, their cumulative grid import/export energy totals, `sensor.fox_battery_charge_total`, `sensor.fox_battery_discharge_total`, `sensor.fox_load_power_total` | Raw kW/kWh and source timestamps archived for later outcome/calibration checks; missing channels reported separately; biased native battery counters are not treated as calibrated truth |

Timestamp age prefers `last_reported` when the API supplies it, otherwise
`last_updated`; this fallback is labelled a state-age proxy and may conservatively
invalidate unchanged values. Solar state age is a receipt/change proxy, not a
proven forecast issue time. Keep receipt time and delivery separate in archives.

Amber represents starts one second after the nominal boundary while duration
and end identify the full slot. Normalise *only* that <=1.01 s quantisation to
`end - duration`; reject any other inconsistency. Identical duplicates may be
deduplicated; conflicting overlap or a gap is invalid. Split price intervals at
all common import/export/solar boundaries and clip the first interval to now.
Do not infer coverage from slot count or use `nem_date` as the start.

## Independent load model and evidence

After this contract freeze, read the last seven complete/recent days of the two
raw power histories through GET only. Integrate their held state transitions in
joint time order, splitting at Brisbane half-hour boundaries. Omit unknown or
out-of-range samples. Build per-day house-only mean kW, then half-hour P50/P90
across days; store coverage and sample counts. Require at least three days for
every bucket before calling the profile mature; otherwise use a labelled
1 kW bootstrap profile. Current load/EV draw overrides the first model interval.
Retrain every six hours, including only data available before generation.

Archive each newly evaluated interval's *as-observed* price/solar curves and
source timestamps in app-owned daily JSONL, with 14-day retention. From v0.1.1
each five-minute bucket keeps its first cycle and, when that cycle was invalid,
also its first valid plan: the first cycle after a boundary often precedes
Amber's new price, so on its own it recorded mostly invalid evidence. Between a
boundary and Amber's publication there is no current price; the result is
`current_price_interval_invalid` and the worker looks again after 15 seconds.
Keep latest
status and last valid profile atomically in `/data`. Store version/policy digest
and model age. Corrupt files are preserved with a timestamped name and rebuilt;
failure to read history never replaces a usable profile with fabricated data.
The shadow builds causal prospective evidence. Do not label retrospective
optimisation on settlement prices as a historical controller replay.

## Outputs and observable acceptance criteria

Ingress shows status/freshness, blockers, inputs/profile quality, policy digest,
central and stress schedules, expected baseline/optimised spend, conditional
benefit, terminal energy, EV envelope and the next advisory action. The advisory
mode is `Force Charge` only when the grid imports while the battery charges,
`Force Discharge` when the battery discharges while the site exports, and
`Self Use` otherwise, including solar-only charging (corrected in v0.1.1). It
does not distinguish feed-in priority or a held battery. JSON exposes
generation and expiry, version, `shadow_only=true`, `actuation_path=none`,
`live_promotion_ready=false` and explicit promotion blockers. Only GET routes
exist. Stale results are labelled expired by the API/UI even if the worker dies.

Canonical criteria copied to Story 459 and native Test Cases:

1. The installed shadow runs with only raw integration inputs and no runtime dependency on Brain4 or any predecessor helper, package, model, file or database table.
2. The shadow cannot issue Home Assistant service calls, state writes or physical-device commands; existing physical writers and configuration remain unchanged.
3. Every valid plan conserves energy, respects reserve and configured power/grid limits, forbids simultaneous opposite flows and matches baseline terminal energy and EV service.
4. Missing, stale, non-finite, conflicting or uncovered inputs produce an explicit invalid/degraded result with no actionable live output, and restart never replays an expired plan.
5. The managed app starts successfully, produces a fresh visible status and plan or explicit source blocker, survives its own restart and can be stopped or removed independently.
6. The release includes source/version provenance, meaningful model and isolation tests, drift preflight, rollback/removal instructions and one mirrored session log; cutover and predecessor cleanup remain separately gated.

## Later cutover and cleanup

1. Accumulate at least 14 complete shadow days, including a cheap-import event,
   summer rewarded-export period, solar shortfall, missing-feed/restart exercise
   and a real EV plug/charge episode. Non-summer behaviour needs seasonal data or
   clearly labelled scenarios; do not claim it has been observed in November.
2. Review metering, forecast error, prospective first-action outcomes and service
   equivalence. Add a physical apply layer only under a separate tracked change,
   retaining one owner per mode/power/current/export-limit output.
3. Prepare a full consumer/ownership inventory before removing old components.
   Raw integrations, hardware settings, history and the current EV guard are
   shared assets, not blanket cleanup targets. Move any needed EV settings and
   trip inputs to owned v5 interfaces before retiring their old owners.
4. Verify safe physical mode, retire the old writers, then enable the reviewed
   new writer in a controlled handover with rollback and explicit authority.
5. Remove old controller packages/helpers/engines only after zero-consumer proof
   and rollback readiness. Never delete `.storage` records by file editing.

The independent app is removable by stopping/uninstalling it and then removing
its local app source directory after preserving wanted evidence. No Core reload
or actuator command is needed. The detailed deployment record is in RUNBOOK.md.
