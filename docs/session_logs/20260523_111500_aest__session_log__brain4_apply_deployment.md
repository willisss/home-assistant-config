# 20260523 11:15 AEST ??? Session Log ??? Brain4 Apply Package Deployed (Gated Closed)

## Summary
Deployed the Brain4 write-path package `brain4_apply.yaml` to the live HA host in a fully gated-closed posture. Brain4 remains observation-only; v2 still controls the FoxESS inverter. Manual cutover sequence is unchanged and still pending.

## Actions
1. Built `ha/brain4_apply.yaml` locally.
   - Approved safe defaults: include Feed-in First gate (validation off), include Force Discharge logic (sell gate off), notify Rich only.
   - Replaced tab-indented section with 4-space indent.
   - Wrapped under top-level key `brain4_apply:` to satisfy `!include_dir_merge_named packages`.
2. Deployed via `sudo tee` to `/config/packages/brain4_apply.yaml` (380 lines, owned root:root).
3. Lint: `python3 yaml.safe_load` clean; 1 top-level key, 3 automations, 1 template block.
4. `homeassistant/check_config` (via supervisor API) returned `[]` ??? no errors.
5. Reloaded domains via supervisor API: `input_select`, `input_number`, `input_datetime`, `input_boolean`, `template`, `automation` ??? all returned `[]`. (`counter` returns 400; counters auto-loaded anyway.)
6. Verified live state immediately after reload.

## Files touched
- Remote: `/config/packages/brain4_apply.yaml` (new)
- Local: `ha/brain4_apply.yaml` (new)
- Local: `docs/brain_v4/CURRENT_STATE.md` (Executive Status, Live Packages, Cutover Checklist updated)
- Local: `docs/session_logs/_mirror_from_ha/20260523_111500_aest__session_log__brain4_apply_deployment.md` (mirror of this log)

## Validation evidence
- `sensor.brain4_effective_desired_mode` = `Self Use`, reason `DISARMED` (armed=false, shadow_mode=false, v2_confirmed=false, v2_apply_off=false, data_fresh=true, shadow_decision=`Force Charge`).
- `sensor.brain4_write_gate_open` = `False`.
- `automation.brain4_apply_foxess_mode` = `on`, `last_triggered=null`, `current=0`.
- `select.fox_work_mode` = `Force Charge` last_changed `01:00:00Z` (set by v2 well before deploy).
- `number.fox_force_charge_power` = 9.9, `number.fox_force_discharge_power` = 9.9 ??? unchanged since 2026-05-22 22:26.
- `automation.arbitrage_brain_v2_apply_foxess_mode` = `on`, last_triggered `01:00:00Z` ??? v2 still in control.

## Safety posture
Brain4 apply cannot write to the inverter unless ALL of the following hold simultaneously:
1. `input_boolean.brain4_controller_armed = on`
2. `input_boolean.brain4_shadow_mode = off`
3. `input_boolean.brain4_v2_apply_disabled_confirmed = on`
4. `automation.arbitrage_brain_v2_apply_foxess_mode = off`
5. `sensor.brain4_data_fresh` not in {False, unknown, unavailable, none}
Today???s posture: condition 3 and 4 are intentionally false; condition 1 is intentionally false. Three independent locks closed.

## Open risks
- A second MBP-side session may still be working against the same live host. Any further changes must read this log first.
- Feed-in First mode has not been live-validated; cutover should not flip `brain4_feed_in_first_validated` to `on` until that test is done.
- `counter.brain4_apply_count` was not exposed by a reload service (400). It loaded correctly anyway, but a future HA restart will re-confirm.

## Next actions
- Continue shadow observation through next Amber price cycle.
- Live-test Feed-in First when convenient and update `brain4_feed_in_first_validated`.
- When Rich is ready, execute the 4-switch manual cutover sequence in HA UI:
  1. Disable `automation.arbitrage_brain_v2_apply_foxess_mode`.
  2. `input_boolean.brain4_v2_apply_disabled_confirmed = on`.
  3. `input_boolean.brain4_shadow_mode = off`.
  4. `input_boolean.brain4_controller_armed = on`.
- After cutover, watch first 3 mode transitions in HA log and write a new session log.

