# Session Log - EV Charge Guard: stop the Tesla draining the home battery

- Timestamp: 2026-07-15 22:16:52 AEST
- Host/context: Local Mac (Claude Code, Opus 4.8), SSH to `ha`, HA REST API, recorder MariaDB.
- Scope: Rich noticed the Tesla charging and draining the FoxESS home battery. Diagnose and fix. Policy chosen by Rich: "also protect the home battery" — only charge the car from genuine solar surplus or cheap grid, never let it drain the FoxESS battery, even below the car's reserve SoC.

## Incident (recorder-confirmed)

The Tesla charged 2026-07-15 18:07 → 21:17, **79% → 98%**, during the 37–39c
evening peak. Sampled flows over that window: FoxESS battery discharging
3.5–4.5 kW while grid import stayed ~0.01 kW — so the car was fed almost
entirely from the home battery, which fell **98% → 66% (~13 kWh)**. Rough
loss ~$3–4 of home-battery reserve poured into the car at peak, recurring
every plugged-in night.

## Root cause — a disconnect, not tuning

Two UI-created (`.storage`) template helpers:
- `sensor.ev_charge_recommendation` — smart: charges only on below-55%
  reserve / cheap import (≤6c) / solar surplus / trip mode; holds at the 80%
  target. It correctly said "Wait for solar or cheap price" tonight.
- `sensor.ev_recommended_charge_current` — the one the apply automation
  actually obeys — ignored ALL of that. Its whole logic: at home + cable +
  laundry-not-heavy → 16A, else 0. No price, SoC, target, solar, or
  reference to the recommendation.

So whenever plugged in, the car charged at 16A regardless — past the 80%
target to the Tesla's own limit, at any price, from any source. Confirmed
live at diagnosis time: recommendation "Hold - enough charge" (car 98% vs 80%
target) while `ev_recommended_charge_current` = 16A and `switch.eva_charge` =
on (stuck on; it stops only when the car hits its own limit, never on HA's
target).

## Fix (version-controlled; underlying .storage helpers untouched)

New package `config/packages/ev_charge_guard.yaml`:
- `sensor.ev_effective_charge_current` gates the charge current on BOTH the
  smart recommendation AND the power source:
  - recommendation must be a "Charge …" state (keeps all existing
    price/SoC/target/reserve/laundry/trip logic), AND one of:
  - trip mode (explicit override — any source), OR
  - cheap grid (`buy <= ev_cheap_charge_price`), OR
  - genuine LIVE solar surplus (`sensor.solar_brain_solar_surplus_power_kw
    >= ev_min_solar_surplus_kw`, new helper default 1.4 kW), with the current
    throttled toward the surplus (light PV-follow: ~0.24 kW/A single phase,
    quantised to 3A steps, min 6A).
  - otherwise 0 — this is what blocks the peak-time battery drain.
  A `reason` attribute reports which branch fired (ALLOW/BLOCK …).
- NOTE `arb_solar_pressure_kwh` was deliberately NOT used for the source gate:
  it is a 24h FORECAST (read 5.41 at night) and would wrongly allow overnight
  battery-draining charging. The live `solar_brain_solar_surplus_power_kw`
  (0.0 at night) is correct.

`config/automations.yaml`: the sole EV actuator (automation id
1778531474733, "EV Smart - apply recommended charge current") had both its
trigger and its `recommended_raw` variable repointed from
`sensor.ev_recommended_charge_current` to `sensor.ev_effective_charge_current`
(sed, 2 occurrences; backup `automations.yaml.bak_pre_ev_guard_20260715`).
Confirmed it is the ONLY automation that writes `switch.eva_charge` /
`number.eva_charge_current`, so the guard is the sole gate (no bypass).

## Validation

- `check_config` valid; input_number/template/automation reloads OK.
- `sensor.ev_effective_charge_current` = 0, reason "BLOCK not-charge-rec
  (Hold - enough charge)" — correct (car at 98% ≥ target).
- Triggering the apply automation turned the stuck `switch.eva_charge`
  **on → off** (effective current 0 → stop). No errors in the container log.

## Known residual / follow-ups

- In FoxESS Self Use, cheap-grid car charging still pulls from the battery
  before grid until the FoxESS floor. Fully eliminating that needs FoxESS
  coordination (hold/no-discharge while the car charges from cheap grid) —
  a Brain4 integration, documented for later, not done here.
- The core EV recommendation helpers still live in `.storage` (un-versioned);
  a future migration into YAML (like the guard) would harden them.
- PV-follow throttling is coarse (3A steps, no per-phase detection); refine if
  cloudy-day amp jitter is annoying.

## Files Touched

Remote: `/config/packages/ev_charge_guard.yaml` (new),
`/config/automations.yaml` (2-line repoint; .bak taken). Local repo: those via
sync + this log.

## Outcome

PASS — car charging now blocked unless solar-surplus / cheap-grid / trip;
stuck-on switch cleared; sole-actuator confirmed.
