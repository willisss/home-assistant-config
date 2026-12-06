# Session Log - FoxESS Counter Mismatch Root Cause and SoC-Reconciled Cost Basis

- Timestamp: 2026-07-15 11:15:50 AEST
- Host/context: Local Mac (Claude Code), SSH to `ha`, HA REST API (long-lived token), read-only MariaDB recorder.
- Scope: Diagnose the long-standing FoxESS battery charge/discharge counter mismatch (lifetime 3,003 kWh charged vs 3,707 kWh discharged, an impossible 123%) and fix its effect on Brain4's cost-basis tracker.

## Diagnosis (recorder-verified)

1. Daily counter deltas show a VARIABLE ratio (1.04-1.52), ruling out fixed
   scaling errors and counter resets.
2. Time-weighted integration of `sensor.fox_invbatpower` (7 s cadence) over
   2026-07-13/14 matches BOTH lifetime counters to within ~2-4%:
   - Jul 13: integral 18.11 / counter 17.8 charge; 23.85 / 23.4 discharge
   - Jul 14: 12.33 / 12.3 charge; 15.51 / 14.9 discharge
   → the counters faithfully integrate the same measurement point, and
   **positive invbatpower = discharging** (confirmed live: -2.118 kW while
   solar-charging).
3. Daily SoC energy balance (SoC x 40.32 kWh vs counters) shows a
   near-CONSTANT ~3.6-4.6 kWh/day "missing charge" that does NOT scale with
   PV (2.8 kWh on the 4.4 kWh-PV day of Jul 5 vs 3.6 kWh on the 22.6 kWh-PV
   Jul 13) — i.e., ~175 W of continuous phantom discharge, consistent with
   inverter self-consumption being metered as battery discharge in FoxESS
   firmware. ~130 kWh/month, matching the 704 kWh lifetime gap over ~5.4
   months.
4. The registers are inverter-firmware values (foxess_modbus holding
   32003/32004 etc.) and cannot be corrected upstream.

## Changes Deployed

`/config/packages/brain4_economics.yaml`
(backup: `.bak_pre_soc_reconcile_20260715`):
- New helper `input_number.brain4_last_soc_kwh`.
- Cost-basis automation deltas are now SoC-derived
  (`current_battery_kwh - last_soc_kwh`, clamped to max_delta as before);
  the FoxESS counters remain recorded for diagnostics only.
- Triggers: counter state-triggers replaced with `sensor.fox_battery_soc`.
- `needs_anchor` now also fires when `last_soc_kwh <= 0` (self-initialises
  the new helper on first run); the >12 kWh drift guard is retained as a
  safety net but should no longer fire, since costed energy now tracks the
  battery by construction.
- Both action branches persist `last_soc_kwh`.

`/config/templates.yaml` (backup: `.bak_pre_batterystate_sign_20260715`):
- `Battery State` display sensor sign inverted — it reported "charging" for
  positive invbatpower, but positive = discharging. Fixed.

## Validation Evidence

- `check_config` valid; input_number/template/automation reloads OK.
- Within ~30 s of reload, the automation self-anchored:
  `last_soc_kwh = 38.707` = costed_energy_kwh = current battery energy
  (96% SoC x 40.32), basis 0.08 (anchor cap holding), cost_basis_valid on.
- `Battery State` now reads "charging" with invbatpower = -2.118 kW
  (mid-morning solar charge) — sign correct.
- Docker log sweep (15 min): no brain4/template/automation errors; only
  pre-existing unrelated noise (Shelly wsrpc, icloud3 Apple auth).

## Expected Outcome

Cost-basis re-anchor churn (previously $1+ jumps on 12 of 28 days) should
drop to near zero; anchors now only on HA restart or operator request. The
sell bar stays honest at basis/0.88 + friction + spread without periodic
import-average poisoning.

## Follow-ups

- `sensor.fox_battery_charge_total` / `_discharge_total` remain biased at
  source; any OTHER consumer of those counters (dashboards, ROI sensors,
  `Battery Degradation Cost Today` which uses fox_battery_discharge_today)
  still inherits ~+4.3 kWh/day discharge overcount. Candidate later fix:
  corrected template counters derived from SoC-reconciled accounting.
- icloud3 "Password SRP Error" recurring in logs (unrelated; user may want
  to re-auth the Apple account).

## Outcome

PASS
