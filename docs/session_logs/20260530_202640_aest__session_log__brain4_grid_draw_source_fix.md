# Session Log - Brain4 Grid Draw Source Fix

## Timestamp (AEST)
2026-05-30 20:26:40 AEST

## Host/context
- Local workspace: `/Users/rich/Documents/New project`
- Remote HA host: `ha` / `192.168.1.9`
- Scope: Correct `sensor.brain4_grid_draw_kw` to use the live FoxESS native import meter for grid-cap safety calculations.

## Actions performed
- Ran session sync baseline and verified canonical docs plus `/config/docs/session_logs/`.
- Consulted Home Assistant template sensor best-practice guidance.
- Compared live and recorder-backed states for `sensor.brain4_grid_draw_kw`, `sensor.fox_grid_consumption`, `sensor.fox_grid_ct`, and `sensor.fox_feed_in`.
- Confirmed `sensor.fox_grid_consumption` is the native positive-import sensor and `sensor.fox_grid_ct` is the signed CT view with negative values during import.
- Evaluated the candidate template in HA before deployment.
- Backed up `/config/packages/brain4_shadow.yaml` to `/config/packages/brain4_shadow.yaml.pre_grid_draw_source_20260530_2027`.
- Patched `sensor.brain4_grid_draw_kw` to prefer `sensor.fox_grid_consumption`, clamp negative values to zero, and expose active `source` attribute.
- Corrected fallback input entity IDs to `sensor.fox_load_power`, `sensor.pv_power_fox`, and `sensor.fox_invbatpower`.
- Ran HA configuration validation and reloaded templates.
- Mirrored updated Brain4 docs into `/config/docs/brain_v4/`.
- Committed local documentation updates as `b6433565ab55515b5c531b76c3766bdecbaf6559`.

## Files touched
Remote HA:
- `/config/packages/brain4_shadow.yaml`
- `/config/packages/brain4_shadow.yaml.pre_grid_draw_source_20260530_2027`
- `/config/docs/brain_v4/CURRENT_STATE.md`
- `/config/docs/brain_v4/OPERATING_RUNBOOK.md`
- `/config/docs/session_logs/20260530_202640_aest__session_log__brain4_grid_draw_source_fix.md`

Local workspace:
- `docs/brain_v4/CURRENT_STATE.md`
- `docs/brain_v4/OPERATING_RUNBOOK.md`

## Validation evidence
- Candidate HA template evaluated successfully as `0.023|sensor.fox_grid_consumption`.
- HA config validation passed: `python -m homeassistant --script check_config --config /config` exited `0`.
- HA template reload succeeded.
- Post-reload live equality check:
  - `sensor.brain4_grid_draw_kw=0.023 kW`
  - `sensor.brain4_grid_draw_kw.attributes.source=sensor.fox_grid_consumption`
  - `sensor.fox_grid_consumption=0.023 kW`
  - `sensor.fox_grid_ct=-0.023 kW`
- Brain4 control posture remained healthy:
  - `sensor.brain4_write_gate_open=True`
  - `sensor.brain4_data_fresh=True`
  - `sensor.brain4_decision=Self Use`
  - `automation.brain4_apply_foxess_mode=on`
- Recent HA logs after reload showed no Brain4/template errors.

## Outcome
PASS

## Next actions
- Observe the next real Force Charge window and confirm `brain4_decision_log` cap diagnostics match native FoxESS grid import under load.
- Restore GitHub remote sync separately when ready; no remote Git changes were attempted in this session.
