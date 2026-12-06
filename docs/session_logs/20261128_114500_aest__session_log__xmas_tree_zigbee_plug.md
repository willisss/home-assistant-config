# Christmas tree plug swap: Meross Wi-Fi to Tuya Zigbee

Timestamp: 2026-11-28 11:45:00 AEST
AI-WRITE-SYNC: spruce-tinsel-bauble-8142
Host/context: HA container Claude Code session, NUC worktree `~/projects/ha-ado-xmas-plug`; Azure DevOps Work Item #523.
Scope: Retire the Meross mss310 tree plug and move the Christmas tree automations onto the new Zigbee plug.

## Actions performed

- Observed prior AI sync marker `heron-marlin-quill-4826` in repo history, then selected a new unused marker.
- Live (registry, not repo-tracked): deleted the meross_lan config entry "Christmas Tree Light Switch" (device c259a2d1…, unavailable). Renamed the Z2M device 0xa4c138be93ba898a to `plug_livingroom_christmastree` (homeassistant_rename false). Set its area to living_room. Renamed `switch.0xa4c138be93ba898a` to `switch.christmastree` (name "Christmas Tree Lights") and the secondary entities to `*.plug_livingroom_christmastree_*`.
- Live (`/config/templates.yaml`, not tracked in ADO): the new plug has no power metering. "Christmas Tree Cost Per Hour" and the tree term in "Total Live Appliance Cost Per Hour" now assume 8.5 W while `switch.christmastree` is on. That figure is the Meross daily max for Dec 2025 to Jan 2026. Templates reloaded.
- Live (HomeKit, not repo-tracked): added `switch.christmastree` to the include list of the HomeKit bridge "HASS - Lights" (entry 01J4V76N…) through its options flow. Now 19 entities. The bridge is already paired, so it appears in the Home app with no re-pairing.
- Repo: `config/automations.yaml`. The three Christmas tree automations (1766276736408, 1766280217871, 1767094320238) now use `switch.christmastree` entity references instead of the removed Meross device_id. The motion-sensor illuminance device trigger is unchanged.

## Files touched

Repo: `config/automations.yaml`, this log.
Live: `/config/templates.yaml`, `/config/automations.yaml` (same three hunks as the PR, deployed after Rich's approval), and this log mirrored to `/config/docs/session_logs/`. Pre-edit copies are kept in the session scratchpad.

## Validation evidence

- The edit script asserted exactly one match per hunk, and no reference to the old device id remains.
- `yaml.safe_load(config/automations.yaml)`: OK.
- Template reload succeeded.
- Live deploy: the hunks applied with exactly one match each, YAML parsed, and `automation.reload` succeeded. All three automations read back `on`, and the turn-off config reads back `switch.turn_off` -> `switch.christmastree`.
- HomeKit options flow returned `create_entry`. `core.config_entries` reads back `switch.christmastree` in the include list.
- The pipeline only covers `agent_workflow/`, which this change does not touch.

Outcome: **PASS**. Deployed live after approval. PR #48 remains open for completion into main.
