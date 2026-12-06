# Session Log - Brain4 Grid Draw Cap

## Timestamp (AEST)
2026-05-29 22:04:13 AEST

## Host/context
- Local workspace: `/Users/rich/Documents/New project`
- Remote HA host: `ha` / `192.168.1.9`
- Local git commit created: `ce9a5de38f18407bc4bfab9ec52146b5a0ecdf1d`
- Scope: Implement Brain4 apply-side max grid draw cap, clean up documentation, and close out for the day.

## Actions performed
- Consulted Home Assistant best-practice guidance for existing automation/package edits.
- Inspected the live Brain4 apply package and confirmed the previous Force Charge path wrote `input_number.brain4_charge_kw` directly to `number.fox_force_charge_power`.
- Backed up the live apply package to `/config/packages/brain4_apply.yaml.pre_grid_cap_20260529_2202`.
- Patched `/config/packages/brain4_apply.yaml` to add `input_number.brain4_max_grid_draw_kw` and calculate `capped_charge_kw` before writing the FoxESS force-charge power.
- Added decision-log diagnostics: `capped_charge_kw`, `max_grid_draw_kw`, `current_grid_draw_kw`, `charge_grid_headroom_kw`, and `charge_limited_by_grid_cap`.
- Ran Home Assistant configuration validation.
- Reloaded reloadable Home Assistant components.
- Mirrored updated local Brain4 docs to `/config/docs/brain_v4/`.
- Committed local documentation updates.

## Files touched
Remote HA:
- `/config/packages/brain4_apply.yaml`
- `/config/packages/brain4_apply.yaml.pre_grid_cap_20260529_2202`
- `/config/docs/brain_v4/CURRENT_STATE.md`
- `/config/docs/brain_v4/OPERATING_RUNBOOK.md`
- `/config/docs/session_logs/20260529_220413_aest__session_log__brain4_grid_draw_cap.md`

Local workspace:
- `README.md`
- `docs/SESSION_LOG_PROTOCOL.md`
- `docs/SESSION_SYNC_CHECKLIST.md`
- `docs/brain_v4/CURRENT_STATE.md`
- `docs/brain_v4/OPERATING_RUNBOOK.md`

## Validation evidence
- Home Assistant config validation passed:
  - `python -m homeassistant --script check_config --config /config`
  - output included `Testing configuration at /config` and exited `0`.
- Reload completed via Home Assistant reload service:
  - result: `Reloaded 16 components`.
- New helper registered:
  - `/config/.storage/core.entity_registry` contains `input_number.brain4_max_grid_draw_kw`.
- Live package contains cap logic:
  - `brain4_max_grid_draw_kw` helper at `/config/packages/brain4_apply.yaml`.
  - `number.fox_force_charge_power` now writes `{{ capped_charge_kw }}`.
- Recent HA logs after reload showed no Brain4/template/config errors; only unrelated Withings warning was observed.
- Remote docs contain the grid cap notes.
- Local git commit created: `ce9a5de38f18407bc4bfab9ec52146b5a0ecdf1d`.

## Outcome
PASS_WITH_NOTES

## Next actions
- If Force Charge appears lower than requested, inspect `brain4_decision_log` fields `charge_limited_by_grid_cap`, `capped_charge_kw`, `current_grid_draw_kw`, and `charge_grid_headroom_kw`.
- Consider adding a dashboard row for `input_number.brain4_max_grid_draw_kw` and the latest cap diagnostics.
- Continue later with the remaining Brain4 gaps: solar-aware refill horizon, event-aware flexible loads, wait-for-better-buy, and sell authorization rebuild.
- Local repository has no configured git remote, so this local commit was not pushed from this workspace.
