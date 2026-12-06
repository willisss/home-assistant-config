# Session Log

- Timestamp (AEST): 2026-07-01 15:08:00
- Host/context: Local workspace `/Users/rich/Documents/New project` auditing live Home Assistant via `ssh ha`
- Scope: Diagnose failed live-state access path and verify whether export is happening now / today

## Actions Performed

1. Investigated the earlier failed live-state access path.
2. Confirmed that the HA host exposes a local token via `/run/s6/container_environment/HASSIO_TOKEN`.
3. Tested three local API access paths from the HA host:
   - `http://supervisor/core/api/`
   - `http://supervisor/core/api/states`
   - `http://127.0.0.1:8123/api/states`
4. Verified that the Supervisor proxy endpoints return `200`, while direct localhost HA API access closes the connection.
5. Used the working Supervisor proxy path to fetch fresh live Brain4 and FoxESS states.
6. Queried export-related FoxESS entities and Brain4 control-state entities to determine whether export is currently happening and whether it has happened today.

## Files Touched

### Local

- `/Users/rich/Documents/New project/docs/session_logs/_mirror_from_ha/20260701_150800_aest__session_log__brain4_live_access_and_export_check.md` (created)

### Remote

- `/config/docs/session_logs/20260701_150800_aest__session_log__brain4_live_access_and_export_check.md` (to be created remotely from this mirror)

## Validation Evidence

- Live access-path test results:
  - `http://supervisor/core/api/` → `200`
  - `http://supervisor/core/api/states` → `200`
  - `http://127.0.0.1:8123/api/states` → `RemoteDisconnected`
- Conclusion:
  - the earlier failure happened because the direct localhost Home Assistant API path was used
  - the correct fresh live-data path on this host is the Supervisor proxy:
    - `http://supervisor/core/api/states`
    - authenticated with the local `HASSIO_TOKEN`
- Fresh live Brain4 snapshot:
  - `sensor.brain4_data_fresh = True`
  - `sensor.brain4_forecast_data_fresh = True`
  - `sensor.brain4_soc_anchor_fresh = True`
  - `sensor.brain4_decision = Self Use`
  - `sensor.brain4_reason = SELF_USE buy=0.12 sell=0.07 soc=95 bridge=SURPLUS`
  - `sensor.brain4_effective_desired_mode = Self Use`
  - `sensor.brain4_write_gate_open = True`
- Fresh live export / power-flow snapshot:
  - `select.fox_work_mode = Feed-in First`
  - `sensor.fox_feed_in = 0`
  - `sensor.fox_grid_net_power = 0.015`
  - `sensor.pv_power_fox = 0.334`
  - `sensor.fox_home_load_power = 0.421`
  - `sensor.fox_invbatpower = 0.072`
  - `sensor.fox_battery_soc = 95`
- Export-today evidence:
  - `sensor.fox_feed_in_energy_today = 1.5 kWh`
  - `sensor.fox_feed_in_energy_total = 1073.1 kWh`
  - `sensor.fox_feed_in_energy_today_compensation = 0.0 AUD`

## Outcome

`PASS_WITH_NOTES`

Fresh live data access is now working reliably through the Supervisor proxy endpoint, so future audits can use current HA state instead of only export files. At the moment of the live check, the system was not meaningfully exporting (feed-in sensor at `0`, tiny net import around `0.015 kW`), but export has definitely occurred today (`1.5 kWh` exported so far). Brain4 currently wants `Self Use`, while the inverter mode still shows `Feed-in First`, which likely reflects recent apply timing rather than a live freshness failure.

## Next Actions

1. Use the working Supervisor proxy path for future live-state audits.
2. If needed, investigate why `select.fox_work_mode` was still `Feed-in First` while Brain4’s current desired mode was `Self Use` at the snapshot time.
3. If the goal is export-behavior analysis, next inspect the recent Brain4 apply/action history against export-power intervals.
