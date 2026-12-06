# 20260523 11:45 AEST ??? Session Log ??? Brain4 Cutover Master Switch Added

## Summary
Replaced the manual 4-switch cutover ceremony with a single master switch and an auto-verifying orchestrator. The 4 underlying booleans remain intact as a manual fallback. Brain4 is still in shadow posture; nothing on the inverter has changed.

## Actions
1. Added `input_boolean.brain4_cutover_master` to `ha/brain4_apply.yaml`.
2. Added three automations:
   - `automation.brain4_cutover_master_on_v2_brain4` (id 1778900000004): orchestrates v2-off -> confirm -> shadow-off -> arm, verifies all 4 + `data_fresh`, notifies; **auto-rolls back to v2 on any failure**.
   - `automation.brain4_cutover_master_off_brain4_v2` (id 1778900000005): reverse cutover - disarm -> shadow-on -> drop confirm -> v2-on.
   - `automation.brain4_cutover_master_sync_on_boot` (id 1778900000006): on HA startup, silently reconciles the master toggle with the actual booleans/v2 state so the UI never lies after a restart.
3. Added idempotency guards in both ON and OFF orchestrators so the boot-sync cannot retrigger the orchestrator side-effects.
4. Deployed via `sudo tee` to `/config/packages/brain4_apply.yaml` (583 lines).
5. Lint passed (PyYAML safe_load); `homeassistant/check_config` returned `[]`.
6. Reloaded `input_boolean` and `automation` via supervisor API.

## Files touched
- Remote: `/config/packages/brain4_apply.yaml` (overwritten)
- Local: `ha/brain4_apply.yaml`
- Local: `docs/brain_v4/CURRENT_STATE.md` (apply package + cutover checklist sections updated)

## Validation evidence
- `input_boolean.brain4_cutover_master` = `off` (matches current shadow posture)
- `automation.brain4_cutover_master_on_v2_brain4` = `on`
- `automation.brain4_cutover_master_off_brain4_v2` = `on`
- `automation.brain4_cutover_master_sync_on_boot` = `on`
- `homeassistant.check_config` -> `[]`

## Safety posture
- Master switch does not bypass the 5-AND gate in `automation.brain4_apply_foxess_mode`; it just sets the inputs together with verification.
- Verification step requires all 4 booleans/automations plus `sensor.brain4_data_fresh` non-False before declaring cutover complete.
- Any failure path executes a full rollback (disarm, shadow on, drop confirm, v2 on) and notifies.
- The 4 underlying booleans remain available for manual operation in emergencies.

## Open risks
- Manually toggling one of the underlying booleans while the master is in the opposite state will desync. The boot-sync only runs on HA start; consider an additional reconcile-on-mismatch automation later if this becomes an operational issue.
- The orchestrator currently uses `automation.turn_off ... stop_actions: true`. If v2 was mid-run during cutover, its pending steps are aborted; this is intentional but worth noting.

## Next actions
- Continue shadow observation.
- Live-test Feed-in First and update `brain4_feed_in_first_validated` when ready.
- When ready for cutover: flip `input_boolean.brain4_cutover_master` to `on`, watch first 3 mode transitions, write a new session log.

