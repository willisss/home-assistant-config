# Session Log

- Timestamp (AEST): 2026-06-26 18:53:06
- Host/context: Local workspace `/Users/rich/Documents/New project` auditing live Home Assistant via `ssh ha`
- Scope: Deep-dive diagnosis of Brain4 stale-input behavior, focusing on `sensor.fox_battery_soc` and `sensor.solcast_pv_forecast_forecast_today`

## Actions Performed

1. Read Home Assistant best-practice guidance (`home-assistant-best-practices`) and local repo audit docs.
2. Inspected live Brain4 config on the HA host:
   - `/config/packages/brain4_shadow.yaml`
   - `/config/packages/brain4_apply.yaml`
   - `/config/packages/brain4_economics.yaml`
3. Confirmed that:
   - Brain4 has a fast SoC integrator built from `sensor.fox_invbatpower`
   - Brain4 freshness gating still evaluates raw `sensor.fox_battery_soc`
   - Brain4 apply logic downgrades to `Self Use` and blocks writes whenever `sensor.brain4_data_fresh` is not fresh
4. Queried the HA entity registry to confirm backing integrations:
   - `sensor.fox_battery_soc` → `foxess_modbus`
   - `sensor.solcast_pv_forecast_forecast_today` → `solcast_solar`
   - `sensor.brain4_data_fresh` → `template`
5. Re-analyzed Brain4 weekly CSV exports (`2026-06-19` to `2026-06-25`) with a focus on `shadow_reason` timing and stale-entity combinations.
6. Attempted recorder and HA core-log inspection. Recorder metadata for the target entities was not available in the query path used, and core logs did not expose recent matching entries.

## Files Touched

### Local

- `/Users/rich/Documents/New project/docs/session_logs/_mirror_from_ha/20260626_185306_aest__session_log__brain4_stale_input_deep_dive.md` (created)
- `/Users/rich/Documents/New project/docs/SESSION_LOG_PROTOCOL.md` (read)
- `/Users/rich/Documents/New project/docs/brain_v4/CURRENT_STATE.md` (read)

### Remote

- `/config/packages/brain4_shadow.yaml` (read)
- `/config/packages/brain4_apply.yaml` (read)
- `/config/packages/brain4_economics.yaml` (read)
- `/config/.storage/core.entity_registry` (read)
- `/config/brain4_logs/brain4_2026-06-19.csv` through `/config/brain4_logs/brain4_2026-06-25.csv` (read)
- `/config/docs/session_logs/20260626_185306_aest__session_log__brain4_stale_input_deep_dive.md` (to be created remotely from this mirror)

## Validation Evidence

- Live config evidence:
  - `/config/packages/brain4_shadow.yaml:121-126` explicitly documents that `sensor.fox_battery_soc` updates slowly (about every 13 minutes on average, with gaps up to about 2.7 hours).
  - `/config/packages/brain4_shadow.yaml:127-177` defines a fast SoC integrator (`sensor.brain4_fast_soc_kwh` / `sensor.brain4_fast_soc_pct`) using `sensor.fox_invbatpower`.
  - `/config/packages/brain4_shadow.yaml:184-223` defines `sensor.brain4_data_fresh`, but its fast freshness list still includes raw `sensor.fox_battery_soc`.
  - `/config/packages/brain4_shadow.yaml:232-258` marks stale raw SoC as `~stale_fast` and stale Solcast as `~stale_slow`.
  - `/config/packages/brain4_apply.yaml:156-167` and `:191-200` downgrade the effective mode to `Self Use` when freshness is false.
  - `/config/packages/brain4_apply.yaml:252-254` blocks apply writes whenever `sensor.brain4_data_fresh` is not fresh.
  - `/config/packages/brain4_economics.yaml:232-245` shows default freshness thresholds:
    - fast sources: `15 min`
    - slow/forecast sources: `180 min`

- Weekly stale pattern evidence from Brain4 CSV exports:
  - Total stale-safe-hold rows: `1391`
  - Breakdown:
    - `fox_only`: `689`
    - `solcast_only`: `274`
    - `both`: `428`
  - Longest fox-only streak:
    - `2026-06-23 12:35-18:00 AEST`
    - `325 minutes`
    - `66 rows`
  - Longest solcast-only streak:
    - `2026-06-23 19:05-23:50 AEST`
    - `284 minutes`
    - `58 rows`
  - Interpretation:
    - raw Fox SoC is the primary single-source stale driver
    - Solcast “today” forecast also generates long stale windows, especially at night
    - the global freshness gate is promoting these stale conditions into controller-wide safe holds

## Outcome

`PASS_WITH_NOTES`

The deep dive indicates that Brain4’s poor weekly performance is primarily caused by freshness-gating design, not by the core optimizer itself. The controller already contains a fast SoC workaround, but the freshness gate still judges battery freshness using the slow raw Fox SoC anchor. Forecast freshness is also treated as a hard global blocker, even when a stale “today” forecast is not operationally critical, particularly after sunset. This results in excessive `SAFE_HOLD_STALE` fallbacks and unnecessary `Self Use` behavior.

## Next Actions

1. Best fix: split freshness into hard-operational freshness vs forecast freshness, and only hard-block writes on the operational set.
2. Replace raw `sensor.fox_battery_soc` in the fast freshness set with a fast-moving battery signal (for example `sensor.brain4_fast_soc_pct` and/or `sensor.fox_invbatpower`), while keeping raw SoC as a slower anchor-health warning.
3. Relax or time-scope Solcast freshness so a stale `forecast_today` does not globally safe-hold Brain4 overnight.
4. As an immediate mitigation, increase the slow freshness threshold and, if desired, slightly raise the fast threshold while the structural fix is prepared.
