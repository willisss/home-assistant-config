# Session Log: Brain v2 Retirement

1) Timestamp (AEST)
- 2026-05-29 21:07:24 AEST

2) Host/context
- Local workspace: /Users/rich/Documents/New project
- Remote HA host: ssh ha, with sudo access for /config writes
- Home Assistant Core validated from the homeassistant container

3) Scope
- Hard-disable Brain v2 as a FoxESS writer while keeping Brain4 active and restart-safe.

4) Actions performed
- Ran protocol baseline: local repo identity/docs/signature checks and remote session log path check.
- Inventoried v2 and Brain4 references in /config/automations.yaml and /config/packages/brain4_apply.yaml.
- Backed up remote HA YAML before each change.
- Patched /config/packages/brain4_apply.yaml:
  - Brain4 gate now treats v2 as safe when v2 apply is not on, instead of requiring exactly off.
  - Cutover rollback/safe-stop no longer re-enables v2.
  - Cutover OFF now leaves v2 retired/disabled.
  - Boot sync no longer silently drops to v2.
  - Brain4 Arm on Restart is now a startup/periodic guard that restores full Brain4 cutover and keeps v2 off.
- Patched /config/automations.yaml:
  - automation.arbitrage_brain_v2_apply_foxess_mode converted to an inert tombstone with false condition and initial_state false.
  - old v2 startup automation now turns input_boolean.arbitrage_brain_controller_armed off rather than on.
- Restarted Home Assistant and ran persistence tests.
- Updated local docs and mirrored remote docs for Brain v2 retirement/current state.

5) Files touched
- Remote HA:
  - /config/packages/brain4_apply.yaml
  - /config/automations.yaml
  - /config/docs/brain_v4/CURRENT_STATE.md
  - /config/docs/brain_v4/OPERATING_RUNBOOK.md
  - /config/docs/session_logs/20260529_210724_aest__session_log__brain_v2_retirement.md
- Remote backups:
  - /config/packages/brain4_apply.yaml.pre_v2_retire_20260529_204559
  - /config/automations.yaml.pre_v2_retire_20260529_204559
  - /config/packages/brain4_apply.yaml.pre_v2_retire_startup_fix_20260529_205741
  - /config/packages/brain4_apply.yaml.pre_v2_retire_periodic_guard_20260529_210105
- Local repo docs:
  - docs/brain_v4/CURRENT_STATE.md
  - docs/brain_v4/OPERATING_RUNBOOK.md

6) Validation evidence
- Config validation command succeeded after each HA YAML patch:
  - sudo docker exec homeassistant python -m homeassistant --script check_config --config /config
- Live HA API after final restart/guard window:
  - automation.arbitrage_brain_v2_apply_foxess_mode = off
  - input_boolean.arbitrage_brain_controller_armed = off
  - input_boolean.brain4_cutover_master = on
  - input_boolean.brain4_controller_armed = on
  - input_boolean.brain4_shadow_mode = off
  - input_boolean.brain4_v2_apply_disabled_confirmed = on
  - sensor.brain4_write_gate_open = True
  - sensor.brain4_data_fresh = True
  - sensor.brain4_grid_lost = False
  - select.fox_work_mode = Self Use during audit window
- Manual trigger of automation.brain4_arm_on_restart restored full Brain4 posture; subsequent periodic guard/restart validation held the desired posture.

7) Outcome
- PASS_WITH_NOTES

8) Next actions
- Watch the first overnight cycle with Brain4 as sole automatic writer.
- Do not re-enable automation.arbitrage_brain_v2_apply_foxess_mode or input_boolean.arbitrage_brain_controller_armed.
- Optional later cleanup: remove v2 decision/notification observability after several stable days, but keep the v2 apply tombstone until there is no operational value in the entity reference.
- Commit local documentation changes if desired; local repo still has no configured Git remote.

Notes
- First persistence restart proved v2 stayed off but Brain4 fell to shadow. This was recovered by converting the restart automation into a periodic guard, then re-testing successfully.
