# Session Log

## Timestamp (AEST)
- 2026-05-23 16:43:31 AEST

## Host / Context
- Local repo: `/Users/rich/HomeAssistant`
- Remote host: Home Assistant via `ssh ha`
- Session scope: Live Brain4 activation audit

## Scope
- Audit Brain4 after user reported v4 brain is active.
- Check control flags, decision posture, recent logs, and recorder-backed snapshot presence.

## Actions Performed
1. Verified local repo baseline (`main == origin/main`).
2. Collected a live Brain4 baseline from HA restore-state for key entities.
3. Reviewed recent HA logs around the activation window for Brain4/FoxESS-related noise.
4. Confirmed relevant entities are registered live:
   - `select.fox_work_mode`
   - `sensor.arbitrage_brain_v2_snapshot`
   - `sensor.brain4_shadow_snapshot`
5. Tested direct supervisor-proxy HTTP state queries from inside the HA container using the available supervisor token path.
6. Recorded the query limitation when the proxy continued returning `401 Unauthorized`.

## Files Touched
### Local
- None

### Remote
- `/config/docs/session_logs/20260523_164331_aest__session_log__brain4_activation_audit.md`

## Validation Evidence
### Live baseline from restore-state
- `input_boolean.brain4_controller_armed=on`
- `input_boolean.brain4_shadow_mode=off`
- `input_boolean.brain4_battery_sell_allowed=on`
- `sensor.brain4_data_fresh=True`
- `sensor.brain4_import_price=0.36`
- `sensor.brain4_export_price=0.1`
- `sensor.brain4_bridge_gap_kwh=7.64`
- `sensor.brain4_bridge_status=SHORT`
- `sensor.brain4_decision=Self Use`
- `sensor.brain4_reason=HOLD_SHADOW bridge=SHORT gap=7.64 buy=0.36 sell=0.1`
- `sensor.brain4_agrees_with_v2=True`
- `sensor.arbitrage_brain_v2_snapshot=2026-05-23T16:40:00.103293+10:00`
- `sensor.brain4_shadow_snapshot=2026-05-23T16:40:00.325008+10:00`

### Recent logs
- No fresh Brain4/FoxESS control errors were seen in the reviewed activation window.
- The visible fresh log noise was unrelated:
  - Adaptive Lighting task-destroyed errors
  - missing `switch.christmastree`

### Entity registration
- `select.fox_work_mode|foxess_modbus_Fox_work_mode|foxess_modbus`
- `sensor.arbitrage_brain_v2_snapshot|arbitrage_brain_v2_snapshot|template`
- `sensor.brain4_shadow_snapshot|brain4_shadow_snapshot|template`

## Failures / Recovery During Session
- Supervisor-proxy HTTP state queries from inside the HA container returned `401 Unauthorized` even though `SUPERVISOR_TOKEN` exists in the environment.
- I did not escalate into deeper token probing. The audit relied on restore-state, entity registry, and recent-log evidence instead.

## Outcome
- PASS_WITH_NOTES

## Next Actions
- Brain4 appears active and currently stable, but future live-control audits would be stronger with a clean direct-state query path.
- In the meantime, use `sensor.brain4_shadow_snapshot` together with `sensor.arbitrage_brain_v2_snapshot` as the recorder-backed audit trail.
