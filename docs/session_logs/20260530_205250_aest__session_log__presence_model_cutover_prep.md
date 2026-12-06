# Session Log

- Timestamp (AEST): 2026-05-30 20:52:50 AEST
- Host/context: Local workspace `/Users/rich/Documents/New project`; live Home Assistant `192.168.1.9` via `ssh ha` and Home Assistant MCP
- Scope: Presence Model lighting cutover readiness audit and shadow-controller hardening

## Actions Performed

- Ran the required startup audit baseline and reviewed the existing Presence Model package, dashboard, live helpers, mirror states, legacy garage automations, and deck manual-switch automation.
- Kept `input_boolean.presence_model_active=off` and both `automation.pm_mirror_*` automations off. No live lighting authority was enabled.
- Backed up `/config/packages/presence_model.yaml` to `/config/packages/presence_model.yaml.bak_20260530_lighting_cutover_prep`.
- Updated `/config/packages/presence_model.yaml`:
  - Removed the forced-off initial state from the master helper and mirror automations so promoted state can restore across restarts.
  - Enforced garage and deck quiet windows in proposal state logic using `ON_QUIET_WINDOW`.
  - Added the missing garage bench light to garage mirror ON/OFF targets.
  - Restricted deck occupancy-driven ON proposals to after dark.
  - Corrected deck countdown elapsed-time calculation to use the most recent deck/backyard presence transition.
- Repaired `automation.deck_light_switch_toggle` so its OFF branch explicitly targets `switch.deck_lights`, and added a description.
- Added and mirrored `docs/lighting/PRESENCE_MODEL.md` with promotion guardrails, checklist, and rollback steps.
- Ran a shadow-only timer test by temporarily setting garage/deck quiet windows to 2 minutes, confirmed both proposals expired from `ON_QUIET_WINDOW` to `OFF_QUIET`, then restored normal values to 8 and 6 minutes.

## Failures And Recovery

- `scp` upload failed because the HA SSH endpoint does not expose an SCP subsystem. Recovered by streaming the file over SSH into `sudo tee`.
- `sudo ha core check` over the SSH shell failed with `unauthorized: missing or invalid API token`. Recovered by using MCP `ha_check_config`, which returned valid.
- Initial local `git add` / `git commit` failed because the sandbox could not create `.git/index.lock`. Recovered by rerunning the scoped commit with approved filesystem permission.

## Files Touched

Remote:

- `/config/packages/presence_model.yaml`
- `/config/packages/presence_model.yaml.bak_20260530_lighting_cutover_prep`
- `/config/docs/lighting/PRESENCE_MODEL.md`
- `/config/docs/session_logs/20260530_205250_aest__session_log__presence_model_cutover_prep.md`

Local:

- `docs/lighting/PRESENCE_MODEL.md`
- `docs/session_logs/_mirror_from_ha/20260530_205250_aest__session_log__presence_model_cutover_prep.md`

## Validation Evidence

- Home Assistant MCP `ha_check_config`: `valid`.
- MCP reload: 16 reloadable components reloaded successfully.
- Controlled timer test:
  - Garage: `ON_QUIET_WINDOW` -> `OFF_QUIET`, countdown `0`.
  - Deck: `ON_QUIET_WINDOW` -> `OFF_QUIET`, countdown `0`.
  - Physical switches remained unchanged and off during the test:
    - `switch.garage_ceilinglight`
    - `switch.garage_benchlight`
    - `switch.deck_lights`
- Restored production quiet windows:
  - `input_number.garage_quiet_minutes=8.0`
  - `input_number.deck_quiet_minutes=6.0`
- Safety gates remain closed:
  - `input_boolean.presence_model_active=off`
  - `automation.pm_mirror_garage_gated=off`
  - `automation.pm_mirror_deck_gated=off`
- No Presence Model or template errors were present in the system log after reload.
- Documentation SHA256 matched local/remote:
  - `d93711571b52ee3b102bb9cfa4d737c91010ccead6f9fb2b23d33f2c867c933c`
- Local documentation commit created:
  - `eb8a199c74195ba6992f65c7a7daeb3229a07aa3`

## Outcome

PASS_WITH_NOTES

The controller is safer and the corrected timeout behavior is verified in shadow mode. Cutover was deliberately deferred so the updated proposal logic can complete a fresh overnight soak before it receives live authority.

## Next Actions

1. Review one fresh overnight shadow period for chatter and unexpected `FORCE_OFF_CAP` proposals.
2. Confirm the preserved immediate garage door/laundry-door turn-on path before promotion.
3. At cutover, disable only conflicting legacy garage OFF writers, enable both PM mirrors, then turn on the PM master.
4. Re-test garage ceiling, garage bench, deck manual switch, and timeout behavior after promotion.
5. Track unrelated HA risks separately: backup creation has reported `No space left on device`; Shelly PM Mini G3 connectivity errors and Adaptive Lighting errors are also present in the system log.
