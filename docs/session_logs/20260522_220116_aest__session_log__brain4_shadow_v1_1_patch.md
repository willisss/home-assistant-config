# Remote Session Log

- Timestamp (AEST): 2026-05-22 22:01:16
- Host: 192.168.1.9
- Scope: deploy + docs (brain4 shadow v1.1)

## Actions
- Reconciled local workspace against verified live mirror; ha/ tidied to: brain4_shadow.yaml, storage/, scripts/archive/, SESSION_LOG_TEMPLATE.md.
- Mirrored remote /config/docs/** under docs/session_logs/_mirror_from_ha/.
- Applied three shadow-only patches to /config/packages/brain4_shadow.yaml:
  1. Robust freshness gate (unknown/unavailable no longer drop to Self Use).
  2. Trigger-based brain4_fast_soc_kwh integrator from fox_invbatpower (7s cadence, RTE 0.96, re-anchored on fox_battery_soc updates) + brain4_fast_soc_pct helper; consumers (Battery SoC kWh, Usable Battery kWh, Bridge Gap, Decision) switched to fast SoC with fall-back to fox_battery_soc.
  3. input_number.brain4_buy_limit_hysteresis (default 0.01) with sticky dead-band in Brain4 Decision; stale-data path now carries last good decision.
- ha core check clean; HA core restarted via supervisor API (reload endpoints returned 401 with supervisor token).
- Backup of pre-patch package retained on host as brain4_shadow.yaml.pre_patch_20260522_215245.

## Files Touched
- Remote:
  - /config/packages/brain4_shadow.yaml (SHA256 183734bc... -> 3541ddcb0e674d49c58e4eebed9ad775605ba8418b11d79c2970c8ca57dacf2d)
  - /config/packages/brain4_shadow.yaml.pre_patch_20260522_215245 (backup)
  - /config/docs/session_logs/20260522_220116_aest__session_log__brain4_shadow_v1_1_patch.md (this log)
- Local:
  - ha/brain4_shadow.yaml (matches new live hash)
  - ha/storage/lovelace.dashboard_arbit.json, ha/storage/lovelace.dashboard_brain4_shadow.json
  - ha/scripts/archive/* (13 ad-hoc scripts retired)
  - docs/session_logs/_mirror_from_ha/** (read-only mirror of remote logs)
  - docs/brain_v4/CURRENT_STATE.md (patch summary added)

## Validation Evidence
- check_config returned no errors; brain4 input_booleans/input_numbers loaded.
- Recorder post-restart:
  - sensor.brain4_fast_soc_kwh updating every ~10s: 28.797 -> 28.779 over 1 min under ~0.7 kW house load.
  - Anchor re-sync visible at 21:58:40 UTC: state 28.8 kWh = 72% x 40 kWh.
  - sensor.brain4_fast_soc_pct = 71.9 vs sensor.fox_battery_soc = 72.
  - sensor.brain4_data_fresh = True post-restart.
  - input_number.brain4_buy_limit_hysteresis present at 0.01.
  - sensor.brain4_decision = Force Charge; sensor.brain4_reason = "BUY_SHADOW bridge=SHORT gap=8.73 buy=0.19" (consistent with ip=0.19 <= buy_limit - hyst = 0.19).

## Outcome
- Status: PASS
- Notes:
  - sensor.brain4_agrees_with_v2 currently False because v2 stayed in Self Use while Brain4 force-charges at ip=0.19; this is now a clean tuning observation (no longer confounded by staleness or oscillation).
  - Observe 24-48h, then evaluate whether to tighten buy_limit or extend hysteresis before considering Brain4 v4 cutover.

## Next Actions
- Daily review of agrees_with_v2 distribution and fast vs anchored SoC drift attribute (source=anchor|integrate).
- If freshness-gate quirks persist, audit Brain4 Data Fresh attribute exposure during HA restart windows.
- Plan the shadow-battery (virtual SoC accumulating brain4-intended-but-unactioned charge) on top of brain4_fast_soc_kwh.