# Session Log - EV Bridge Demand Capped at Real Headroom-to-Target

- Timestamp (see filename) AEST. Host: SSH `ha`, HA REST API, recorder MariaDB.
- Scope: Morning health check found the overnight bridge counting the full
  static 33.6 kWh EV forecast even though the car was at 99% (plugged in),
  inflating overnight_required to 45.95 kWh and forcing a phantom
  bridge_status = SHORT.

## Root cause
Yesterday's EV cable gate (2026-07-14) counts EV demand only when the cable is
connected — but it used the raw `sensor.arb_ev_forecast_kwh`, which is pinned
to the static manual `input_number.arb_ev_expected_kwh_today` (33.6). With the
car now normally left plugged in, that counted a full charge every night
regardless of the car's actual SoC. Harmless while the price gate blocked the
buy (buy 0.23 > limit 0.20 this morning), but it would force an unnecessary
charge as soon as price dipped below the limit, and could suppress sells.

## Fix
In `config/packages/brain4_shadow.yaml`, all three EV-count spots
(Bridge Required state + its ev_counted_kwh attribute + Overnight Required
state) now cap EV demand at the real remaining headroom to the car's charge
target:
  ev = min(arb_ev_forecast_kwh, max(0, (ev_smart_target_soc - eva_soc) *
           ev_battery_capacity_estimate / 100))   [when cable/smart/soc valid]
At 99% vs 80% target -> 0; at 40% -> ~28 kWh. Trip mode is respected because
ev_smart_target_soc already rises to 100 on a trip. New ev_excluded_reason
value `ev_at_or_above_target`. Backup:
`brain4_shadow.yaml.bak_pre_ev_topup_20260716`.

## Validation (live, post reload)
- check_config valid; template reload clean; no errors in container log.
- overnight_required 45.95 -> 24.34 kWh; bridge_required ev_counted 0.0,
  reason ev_at_or_above_target; overnight_gap +15.88 -> -8.74;
  bridge_status SHORT -> SURPLUS.
- Timing: price had dropped to 0.10 (<= 0.20 limit); pre-fix the phantom-SHORT
  bridge would have Force Charged to cover 33.6 kWh of non-existent EV demand.
  Post-fix the brain correctly reads SURPLUS and holds Self Use.

## Also confirmed healthy this morning
- Zero work-mode changes 22:35 (15th) -> 07:38 (16th): hysteresis fixes holding.
- EV guard working: car 99%, ev_effective_charge_current 0, switch off.
- Ledger shadow reconciled to SoC. Error log clean.
- Battery at ~49-53% this morning is a one-off hangover from the pre-guard EV
  drain the night before; day bridge covered by today's solar.

## Outcome
PASS.
