# Session Log

- Timestamp (AEST): 2026-07-01 15:25:30
- Host/context: Local workspace `/Users/rich/Documents/New project` auditing live Home Assistant via `ssh ha`
- Scope: Full audit of Brain4 export behavior using live HA state, HA history, and post-change Brain4 decision logs

## Actions Performed

1. Reviewed local session-log protocol.
2. Queried fresh live HA state via the working Supervisor proxy path.
3. Pulled current Brain4 decision state, desired mode, and FoxESS export-related sensors.
4. Pulled HA history for:
   - `sensor.fox_feed_in_energy_today`
   - `sensor.fox_feed_in_energy_total`
   - `select.fox_work_mode`
   - `sensor.brain4_effective_desired_mode`
   - `sensor.fox_feed_in`
   - `sensor.fox_grid_net_power`
5. Analyzed post-change Brain4 CSV exports (`2026-06-26` to `2026-06-30`) for `Feed-in First` decisions and their reasons.
6. Cross-checked whether live export behavior aligns with Brain4 export-intent signals or looks like incidental spill.

## Files Touched

### Local

- `/Users/rich/Documents/New project/docs/session_logs/_mirror_from_ha/20260701_152530_aest__session_log__brain4_export_behavior_audit.md` (created)
- `/Users/rich/Documents/New project/docs/SESSION_LOG_PROTOCOL.md` (read)

### Remote

- `/config/brain4_logs/brain4_2026-06-26.csv` through `/config/brain4_logs/brain4_2026-06-30.csv` (read subset used for analysis)
- `/config/docs/session_logs/20260701_152530_aest__session_log__brain4_export_behavior_audit.md` (to be created remotely from this mirror)

## Validation Evidence

- Fresh live access path:
  - `http://supervisor/core/api/states` via `HASSIO_TOKEN` works
  - direct `http://127.0.0.1:8123/api/states` does not

- Current live snapshot (AEST afternoon, 2026-07-01):
  - `sensor.brain4_decision = Self Use`
  - `sensor.brain4_effective_desired_mode = Self Use`
  - `select.fox_work_mode = Feed-in First`
  - `sensor.fox_feed_in = 0`
  - `sensor.fox_grid_net_power = 0.016`
  - `sensor.brain4_export_price = 0.08`
  - `sensor.brain4_required_profitable_sell_price = 0.3141`
  - Interpretation: at snapshot time, there was no meaningful export, and the export price was far below the threshold needed for profitable battery export.

- Export energy by day (from HA history):
  - `2026-06-26`: max `sensor.fox_feed_in_energy_today = 1.5 kWh`
  - `2026-06-27`: no recorder evidence returned for daily feed-in sensor
  - `2026-06-28`: no recorder evidence returned for daily feed-in sensor
  - `2026-06-29`: max `sensor.fox_feed_in_energy_today = 1.1 kWh`
  - `2026-06-30`: `0.0 kWh`
  - `2026-07-01`: `1.5 kWh` so far at audit time

- Post-change Brain4 `Feed-in First` decisions from CSV exports:
  - `2026-06-26`: `0`
  - `2026-06-27`: `0`
  - `2026-06-28`: `0`
  - `2026-06-29`: `25`
  - `2026-06-30`: `0`
  - All observed post-change `Feed-in First` reasons were `SOLAR_SPILL ...` style reasons, with SoC in the `95-100%` range and low export prices around `$0.03-$0.04/kWh`.

- Today’s mode/export behavior window (`2026-07-01 13:30-15:30 AEST`):
  - `select.fox_work_mode` toggled between `Self Use` and `Feed-in First`
  - `sensor.brain4_effective_desired_mode` also toggled between `Self Use` and `Feed-in First`
  - observed `sensor.fox_feed_in` bursts were small/intermittent: about `0.06-0.30 kW`
  - corresponding `sensor.fox_grid_net_power` flips negative during those bursts (for example `-0.26`, `-0.12`, `-0.063`)
  - Interpretation: export is happening in short spill windows, not as sustained intentional battery discharge for arbitrage.

## Outcome

`PASS_WITH_NOTES`

Since the June 26 Brain4 fixes, export behavior looks restrained and sensible. The system has exported energy on some days, but the evidence indicates this is primarily **solar spill export** rather than **battery export arbitrage**. The strongest evidence is that:

1. post-change `Feed-in First` decisions only appeared on `2026-06-29`,
2. those decisions were all driven by `SOLAR_SPILL` reasons,
3. live export-price conditions (`$0.08/kWh`) remain far below the required profitable battery-export threshold (`$0.3141/kWh`), and
4. live export bursts are brief and small rather than sustained.

## Next Actions

1. Investigate why there are recorder gaps for `sensor.fox_feed_in_energy_today` on some days (`2026-06-27`, `2026-06-28`) if you want a perfect daily export ledger.
2. Investigate the brief lag/mismatch where `select.fox_work_mode` can remain `Feed-in First` after Brain4 has already returned to `Self Use`.
3. If you want a deeper export audit, the next step is a per-interval correlation between:
   - `select.fox_work_mode`
   - `sensor.brain4_effective_desired_mode`
   - `sensor.fox_feed_in`
   - `sensor.fox_invbatpower`
   to prove whether any export bursts are battery-backed or PV-only.
