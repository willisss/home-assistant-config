# Session Log

- Timestamp (AEST): 2026-05-27 06:52:42 AEST
- Host/context: local workspace /Users/rich/Documents/New project, live HA reached via ssh ha
- Scope: investigate why Brain4 appeared to turn off

## Actions performed

1. Ran session sync baseline and remote log-path check.
2. Checked live Brain4-related restore-state values.
3. Inspected recent HA container logs.
4. Inspected the live /config/packages/brain4_apply.yaml boot-sync logic.

## Files touched

### Remote read
- /config/packages/brain4_apply.yaml
- /config/packages/brain4_shadow.yaml
- /config/docs/session_logs/20260527_065242_aest__session_log__brain4_turnoff_cause.md

### Local
- none

## Validation evidence

- Live state at inspection:
  - input_boolean.brain4_cutover_master=on
  - input_boolean.brain4_controller_armed=on
  - input_boolean.brain4_shadow_mode=off
  - input_boolean.brain4_v2_apply_disabled_confirmed=on
  - automation.arbitrage_brain_v2_apply_foxess_mode=on
  - sensor.brain4_decision=unknown
  - sensor.brain4_reason=unknown
  - sensor.brain4_data_fresh=unknown
- Recent HA logs show a restart around 2026-05-27 06:41 AEST.
- Live brain4_apply.yaml currently contains the simpler boot sync:
  - Brain4 - Cutover Master Sync on Boot
  - 45s delay
  - only syncs the master boolean to observed posture
  - does not restore full cutover posture if master was already on
- The earlier startup-hardening logic that preferentially restored full cutover state is not present in the live file.

## Outcome

PASS_WITH_NOTES

## Next actions

1. Reapply the startup hardening so a restart with brain4_cutover_master already on restores full cutover posture before rollback.
2. Optionally add a notification when HA restart leaves Brain4 in a mismatched half-cutover state.

## Failures and recovery

- Simple recorder-history queries were not useful in this session.
- The decisive evidence came from live state plus HA restart logs plus the current live package contents.
