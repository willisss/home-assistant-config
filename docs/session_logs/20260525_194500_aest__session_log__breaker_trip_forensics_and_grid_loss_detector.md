# Session Log — Breaker Trip Forensics & Corrective Diagnosis
**Date:** 2026-05-25 19:45 AEST
**Author:** Copilot (workspace agent, Win11 VS Pro)
**Supersedes (partially):** 20260525_080156_aest__session_log__low_battery_diagnosis.md

---

## Executive summary
The remote AI's earlier diagnosis of the 04:00 low-battery condition as a
"Brain v4 under-reserved overnight tuning gap" was **incorrect**. The true
root cause was a **grid-supply breaker trip at 2026-05-23 15:52:20 AEST**.
The FoxESS inverter ran in EPS (island) mode for **~37 hours**, slowly
draining the battery to keep the house alive, until the battery couldnt
sustain the load at 04:03:13 AEST 2026-05-25 and the inverter went fully
offline. The user manually reset the breaker at 04:29:45 AEST.

Brain v4's logic was correct throughout: it flipped to Force Charge at
21:10:23 (SoC=20%), but with no grid available Force Charge was a no-op.
The 04:05 `SAFE_HOLD_STALE` correctly refused to write to a half-rebooted
inverter — that was a feature, not a bug.

---

## Forensic timeline (corrected)

| Time (AEST)        | Event                                                       | Evidence |
|--------------------|-------------------------------------------------------------|----------|
| 2026-05-23 15:52:20 | **Breaker trips** — `fox_rvolt` 232 V → 6.1 V              | history crossing |
| 2026-05-23 → 25     | Inverter islands house on battery; `fox_eps_rvolt` ~230 V  | `fox_grid_consumption` flat at 0.001 kW, `fox_grid_consumption_energy_today` = 0 kWh |
| 2026-05-24 21:10:23 | Brain v4 → Force Charge (SoC=20%) — correct decision, no-op | `select.fox_work_mode` change |
| 2026-05-24 21:19:30 | Big load (HW?) drew 3.3 kW from battery briefly             | `fox_home_load_power` 1.2 → 3.3 kW |
| 2026-05-25 04:03:13 | Inverter low-voltage cutoff; all FoxESS sensors `unavailable`; house load → 0 W | full sensor blackout |
| 2026-05-25 04:29:45 | **User resets breaker**; `fox_rvolt` returns to 234.5 V; inverter reboots to Self Use, SoC=7% | history recovery |
| 2026-05-25 04:30:04 | Brain v4 → Force Charge (correct recovery)                  | `sensor.brain4_decision` |

## Sensor signature of grid loss
- `sensor.fox_rvolt` (grid-side) < 100 V (typically pins at 6.1 V open-circuit float)
- `sensor.fox_eps_rvolt` (EPS/house-side) stays > 100 V (inverter islanding)
- `sensor.fox_grid_consumption` ≈ 0 indefinitely
- `sensor.fox_grid_consumption_energy_today` does not increment

This pattern is distinct from a **full inverter outage**, where BOTH
voltages go `unavailable` simultaneously and `fox_home_load_power` reads 0.

## Tuning re-evaluation
**Do not raise the overnight reserve based on the original diagnosis.**
The 6-hour bleed-down from 20% → 7% occurred under EPS-only conditions
where the battery was the *only* energy source. In normal grid-connected
operation, Force Charge at 21:10 would have refilled the battery. Raising
the reserve buffer would just buy unnecessary grid energy every night.

## Changes deployed this session
1. **`sensor.brain4_grid_lost`** template sensor (in `brain4_shadow.yaml`):
   - State `True` iff `fox_rvolt < 100 V` AND `fox_eps_rvolt > 100 V`
   - Attribute `reason`: `GRID_OK` / `GRID_LOST_ISLANDING` / `INVERTER_OFFLINE` / `SENSORS_UNAVAILABLE`
   - Distinguishes mains loss from inverter failure
2. **`automation.brain4_grid_loss_alarm`** (id `1778900000007`, in `brain4_apply.yaml`):
   - Edge-triggered on state transitions with 60 s debounce
   - Loss notification uses iOS critical-alert push (audible regardless of mute)
   - Restore notification uses standard channel
   - Tag `brain4_grid_loss` ensures replacement, not stacking

## Validation
- `ha core check_config` → `valid` (no errors/warnings)
- `sensor.brain4_grid_lost` live = `False`, `reason = GRID_OK`,
  `grid_voltage = 237.2 V`, `eps_voltage = 236.7 V`
- `automation.brain4_grid_loss_alarm` = `on`
- Local ↔ remote SHA256 match for both packages

## Follow-ups (not done in this session)
- Investigate **what tripped the breaker** at 15:52 on 2026-05-23 (load logs in that minute were outside the queried 7-hour window — needs separate pull).
- Consider adding `fox_grid_consumption_energy_today` (no increment for 30 min while load > 0) as a second-source confirmation that the grid feed is dead.
- Consider letting Brain v4 publish a `GRID_LOST` reason code in `sensor.brain4_reason` and short-circuit Force Charge decisions when grid is down (current decision logic is unaware).
- Re-explain to the user that the earlier Tesla "voltage sag at 189–196 V" was almost certainly the EPS inverter struggling under EV + HW load — not a Tesla circuit issue.

## Files touched
- `/config/packages/brain4_shadow.yaml`  (SHA `6f99dc7d…`)
- `/config/packages/brain4_apply.yaml`   (SHA `9346e38d…`)