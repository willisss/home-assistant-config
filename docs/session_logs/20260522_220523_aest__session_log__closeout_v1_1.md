# Session Log ? Brain4 Shadow v1.1 Closeout Pass

Timestamp (host clock): 20260522_220523 AEST
Scope: final protocol-compliant closeout for the v1.1 patch session
Operator: GitHub Copilot (agent) on behalf of richardwil_dau

## Checklist (docs/SESSION_SYNC_CHECKLIST.md)
- A) Repo identity     : PASS_WITH_NOTES ? workspace path correct; local shell has no git binary and no .git dir on this VM. Source of truth = live HA + remote session logs (poor-man's commit protocol).
- B) Canonical docs    : PASS ? all 7 required docs present.
- C) Protocol signature: PASS ? SESSION_LOG_PROTOCOL.md references /config/docs/session_logs/ and the YYYYMMDD_HHMMSS_aest__session_log.md pattern; README links it.
- D) Remote log path   : PASS ? /config/docs/session_logs/ exists, 6 prior logs visible.
- E) Live baseline     : PASS ? see entity snapshot below.
- F) Session-end output: PASS ? this file.

## Live baseline snapshot (post-restart)
- sensor.brain4_data_fresh                = True
- sensor.brain4_decision                  = Force Charge
- sensor.brain4_reason                    = BUY_SHADOW bridge=SHORT gap=8.7 buy=0.19
- sensor.brain4_agrees_with_v2            = False  (expected ? Brain4 force-charging on hysteresis exit while v2 stays Self Use)
- sensor.arbitrage_brain_v2_decision      = Self Use
- sensor.brain4_fast_soc_kwh              = 28.71  (updating every ~10s)
- sensor.brain4_fast_soc_pct              = 71.8   (vs real fox_battery_soc = 72)
- sensor.brain4_bridge_gap_kwh            = 8.7  (SHORT)
- sensor.brain4_import_price / export     = 0.19 / 0.10
- input_number.brain4_buy_limit_hysteresis = 0.01
- input_boolean.brain4_shadow_mode        = on
- input_boolean.brain4_controller_armed   = off (shadow only ? no writes)

## Artefact verification
- /config/packages/brain4_shadow.yaml SHA256 = 3541ddcb0e674d49c58e4eebed9ad775605ba8418b11d79c2970c8ca57dacf2d
- Local ha/brain4_shadow.yaml SHA256 matches live (PACKAGE: MATCH)
- Pre-patch backup retained: /config/packages/brain4_shadow.yaml.pre_patch_20260522_215245
- ha/storage/lovelace.dashboard_arbit.json           : MATCH live
- ha/storage/lovelace.dashboard_brain4_shadow.json   : MATCH live
- docs/brain_v4/CURRENT_STATE.md references v1.1, brain4_fast_soc, hysteresis, and the 3541ddcb hash.

## Patch effectiveness evidence (since 21:55 restart)
- brain4_data_fresh distribution: True dominates (1 transient 'unknown' at boot, then stable).
- brain4_fast_soc_kwh ticks every ~10s and re-anchors to fox_battery_soc updates.
- brain4_reason rotates through BUY_SHADOW bridge=SHORT gap=8.0?8.7 buy=0.19/0.21 ? hysteresis exit at 0.21 holds Force Charge as designed.

## Outcome
PASS_WITH_NOTES
Notes:
1. No local git available on this VM; "full commit" expressed via this remote session log + matching SHA256s.
2. brain4_agrees_with_v2 = False is expected and informative for the new observation window; not a regression.

## Open risks
- Hysteresis tuning may need adjustment after 24?48h of observation (currently 0.01 buy-limit dead-band).
- Shadow-battery layer is still an open design choice; defer until fast-SoC + hysteresis behavior is validated over a full Amber cycle.
- Topology drift: Brain4 Shadow remains a standalone dashboard; Arbit dashboard does not re-embed it. Decision deferred.

## Next actions
1. Observe Brain4 shadow over the next 24?48h, focus on:
   - data_fresh true/false ratio
   - decision/reason oscillation around 0.20 buy line
   - fast_soc_pct drift vs fox_battery_soc anchor
2. Decide hysteresis value (keep 0.01 vs widen).
3. Re-evaluate shadow-battery layer vs straight Brain4 cutover.
4. On next session start, run docs/SESSION_SYNC_CHECKLIST.md A?F before any change.

