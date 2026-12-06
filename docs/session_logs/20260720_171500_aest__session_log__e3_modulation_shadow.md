# Session Log — E3: EV Modulation Control Law Deployed as Shadow

**Timestamp:** 2026-07-20 17:15:00 AEST
**Run type:** interactive (Rich present).
**Scope:** phase E3 — implement the amperage-modulation control law as a shadow.
**Feeds nothing.** Verified by grep: zero references to `ev_shadow_*` outside its
own package, in `packages/`, `automations.yaml` or `templates.yaml`.

## What shipped

New package `config/packages/ev_modulation_shadow.yaml`:

| entity | purpose |
|---|---|
| `sensor.ev_shadow_target_amps` | the control law's output, 0–max, with a `branch` attribute naming the decision |
| `sensor.ev_shadow_solar_surplus_kw` | surplus the car could take **without** touching the home battery |
| `sensor.ev_shadow_divergence_a` | shadow minus live binary control — the number E4 replays |
| `input_number.ev_min_amps` | 1 A, tunable |
| `input_number.ev_volts_per_amp` | 230, calibration |

**Surplus is computed independently, not from `brain4_solar_surplus_power_kw`,**
which still reads the biased `fox_home_load_power` (+276 W). The shadow uses the
native `fox_load_power` (+87 W) and **subtracts the car's own draw** — without
that, house load includes the car once charging starts, surplus collapses to ~0,
and the controller would oscillate.

**`switch.eva_charge` is not referenced anywhere in the package.** It read `off`
while the car was demonstrably drawing 12 A.

## Branch validation — 17 scenarios, rendered not injected

Injecting `sensor.amber_general_price` or `select.fox_work_mode` would risk a
**real** inverter action (`aggressive_buy_ok` fires at ≤6c and would grid-charge at
the true 0.35 peak). So the law was rendered through `/api/template` with
substituted locals — no state touched.

| scenario | amps | branch |
|---|---|---|
| evening peak, no sun | 0 | no_source_would_drain_battery |
| cheap grid 4c | 15 | cheap_grid |
| solar surplus 2.3 kW | 10 | solar_surplus_modulated |
| solar surplus 0.9 kW | 3 | solar_surplus_modulated |
| solar surplus 0.15 kW | 0 | solar_surplus_modulated |
| solar surplus 6 kW | 15 | solar_surplus_modulated (clamped) |
| Force Charge @ 18c | 15 | grid_via_force_charge |
| Force Charge @ 35c | 0 | no_source_would_drain_battery |
| home battery 96% | 15 | battery_full_would_export |
| car below reserve | 15 | OVERRIDE_below_reserve |
| trip mode | 15 | OVERRIDE_trip |
| car at target | 0 | at_target |
| SoC unknown | 0 | soc_unknown_fail_closed |
| unplugged / away | 0 | unplugged / away |
| surplus unavailable | 0 | inputs_unavailable_fail_closed |
| min_amps 5, surplus 0.9 kW | 0 | solar_surplus_modulated |

Every failure mode falls to **0 A**, which is the safe direction.

## Defect found and fixed during validation — `round()` over-drew

First render had 0.15 kW surplus → **1 A = 0.23 kW**, i.e. drawing 80 W *more*
than the surplus, straight out of the arbitraged battery at ~25c replacement —
contradicting the branch's entire purpose. `round()` can overshoot by half an amp
(~115 W at 230 V).

Changed to `| int` (floor). Cost is up to 1 A of un-captured free solar, which
merely exports at the feed-in rate. Same intent as the deliberately-high
`volts_per_amp` default: **always under-shoot**. Re-verified: 0.15 kW → 0 A,
0.9 kW → 3 A (0.69 kW), 2.3 kW → 10 A (2.30 kW). No branch now exceeds its budget.

## Also worth recording — I hit the `str.replace` trap in my own test harness

The first scenario run failed with HTTP 400. Cause: substituting `SOC` before
`MINSOC`/`SOCKNOWN` corrupted them (`MINSOC` → `MIN62`), producing invalid Jinja.
Same family as the documented `str.replace` trap that has bitten this system
twice. Fixed by substituting **longest key first**. Worth remembering that the
trap applies to throwaway test harnesses too, not just deploy scripts — and that
it surfaced as an opaque 400 rather than a wrong answer, which was lucky.

## Runtime max, not hardcoded

`max_amps` is read from `state_attr('number.eva_charge_current','max')` at
evaluation time. That attribute has reported 15, 16 and 32 at different times, so
a constant would silently clamp wrong.

## Verification

`check_config` → `[]`; YAML parsed in-container; no unique_id collisions in
`packages/` or `core.entity_registry`. Live now: `target_amps` 0,
branch `no_source_would_drain_battery`, divergence 0 A — shadow and live agree at
this instant, which is correct at 0.35 with no sun.

## Next — E4

Replay the law against ≥1 week of price and solar history and report: kWh
delivered, average c/kWh, kWh sourced from battery vs solar vs grid, and writes
per day. Success criteria from the design doc: **≥90% of cheap/solar energy
captured** (vs ~14% today), **<40 writes/day**, **zero kWh from the home battery
in Self Use without an override**.

Also still open for E3 observation: confirm 1–4 A **holds under load** by measured
house-load delta — owner-reported but not yet verified that way. Needs the car
plugged in during a cheap window; tomorrow midday is the natural slot.
