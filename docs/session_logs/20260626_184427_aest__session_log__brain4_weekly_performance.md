# Session Log

- Timestamp (AEST): 2026-06-26 18:44:27
- Host/context: Local workspace `/Users/rich/Documents/New project` auditing live Home Assistant via `ssh ha`
- Scope: Brain4 weekly performance audit covering the last full 7 days of exported decision logs (`2026-06-19` through `2026-06-25`)

## Actions Performed

1. Reviewed local audit guidance:
   - `docs/SESSION_LOG_PROTOCOL.md`
   - `docs/brain_v4/CURRENT_STATE.md`
2. Confirmed HA host time and inspected live Brain4 package/entity names on the HA box.
3. Attempted recorder-style history inspection for Brain4 entities and found Brain4 recorder rows were not readily available for this audit path.
4. Located nightly Brain4 CSV exports under `/config/brain4_logs/`.
5. Inspected CSV schema and sample rows from `brain4_2026-06-25.csv`.
6. Aggregated the last full week of Brain4 CSV exports (`2026-06-19` to `2026-06-25`) to summarize:
   - total decision rows
   - decision mix
   - top reason strings
   - per-day counts
7. Noted one non-impacting command typo during an early `wc -l` check that accidentally included `2026-06-10.csv`; final Python aggregation used the correct 7-day file set.

## Files Touched

### Local

- `/Users/rich/Documents/New project/docs/SESSION_LOG_PROTOCOL.md` (read)
- `/Users/rich/Documents/New project/docs/brain_v4/CURRENT_STATE.md` (read)
- `/Users/rich/Documents/New project/docs/session_logs/_mirror_from_ha/20260626_184427_aest__session_log__brain4_weekly_performance.md` (created)

### Remote

- `/config/packages/brain4_apply.yaml` (read)
- `/config/brain4_logs/brain4_2026-06-19.csv` (read)
- `/config/brain4_logs/brain4_2026-06-20.csv` (read)
- `/config/brain4_logs/brain4_2026-06-21.csv` (read)
- `/config/brain4_logs/brain4_2026-06-22.csv` (read)
- `/config/brain4_logs/brain4_2026-06-23.csv` (read)
- `/config/brain4_logs/brain4_2026-06-24.csv` (read)
- `/config/brain4_logs/brain4_2026-06-25.csv` (read)
- `/config/docs/session_logs/20260626_184427_aest__session_log__brain4_weekly_performance.md` (to be created remotely from this mirror)

## Validation Evidence

- Weekly aggregation window: `2026-06-19` through `2026-06-25`
- Total logged decision rows: `2117`
- Decision mix:
  - `Self Use`: `1900` (`89.7%`)
  - `Force Charge`: `165` (`7.8%`)
  - `Feed-in First`: `52` (`2.5%`)
- Dominant reason patterns:
  - `689` rows: `SAFE_HOLD stale_count=1 stale=sensor.fox_battery_soc~stale_fast`
  - `428` rows: `SAFE_HOLD stale_count=2 stale=sensor.fox_battery_soc~stale_fast|sensor.solcast_pv_forecast_forecast_today~stale_slow`
  - `274` rows: `SAFE_HOLD stale_count=1 stale=sensor.solcast_pv_forecast_forecast_today~stale_slow`
- Combined top stale/safe-hold rows: `1391 / 2117` (`65.7%`)
- Per-day row counts remained steady at roughly `297` to `309` rows/day, indicating the decision loop kept running consistently.

## Outcome

`PASS_WITH_NOTES`

Brain4 appears operationally steady over the last week, with regular decision logging and no sign that the decision loop stopped running. However, performance quality was materially constrained by stale input data, especially `sensor.fox_battery_soc` and `sensor.solcast_pv_forecast_forecast_today`, which pushed the controller into `SAFE_HOLD` behavior for most of the week. This suggests a data freshness problem more than a core decision-engine outage.

## Next Actions

1. Audit why `sensor.fox_battery_soc` is frequently entering `stale_fast`.
2. Audit why `sensor.solcast_pv_forecast_forecast_today` is frequently entering `stale_slow`.
3. Check whether Brain4 decision/apply success should also be exported with an explicit apply-status field, since the weekly CSV did not expose a populated apply outcome.
4. If desired, run a follow-up correlation pass against HA restarts, Fox telemetry freshness, and Solcast update cadence.
