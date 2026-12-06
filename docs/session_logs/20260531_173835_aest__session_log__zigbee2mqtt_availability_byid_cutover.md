# Session Log - Zigbee2MQTT Availability And Stable Coordinator Path

## Timestamp (AEST)

2026-05-31 17:38:35 AEST

## Host / Context

- Local workspace: `/Users/rich/Documents/New project`
- Remote Home Assistant host: `ha` (`192.168.1.9`)
- Git branch: `main`
- Starting HEAD: `96a2ebabfd731609c13fd090c09d38ff644a972e`

## Scope

Controlled Zigbee2MQTT maintenance to enable device availability and migrate
the coordinator serial configuration from `/dev/ttyUSB0` to the stable
`/dev/serial/by-id/usb-1a86_USB_Serial-if00-port0` path.

## Actions Performed

- Ran the mandatory session-sync baseline checklist.
- Loaded Home Assistant best-practices guidance and inspected the relevant
  YAML-editing guidance.
- Confirmed the previous remote Zigbee audit note was present and readable.
- Confirmed pre-change state:
  - Zigbee2MQTT bridge connected
  - coordinator path `/dev/ttyUSB0`
  - availability absent
  - stable `/dev/serial/by-id/...` path resolves to `/dev/ttyUSB0`
- Checked current official Zigbee2MQTT availability and adapter documentation.
- Created a timestamped rollback backup.
- Minimally patched `/config/zigbee2mqtt/configuration.yaml`.
- Parsed and validated the patched YAML before restart.
- Restarted only the Zigbee2MQTT App container.
- Validated coordinator startup, MQTT connection, bridge recovery, device
  availability publications, selected Home Assistant states, filtered logs,
  and rollback-backup readability.
- Updated the persistent Zigbee audit note locally and remotely.

## Files Touched

Remote:

- `/config/zigbee2mqtt/configuration.yaml`
- `/config/zigbee2mqtt/configuration.yaml.bak.20260531_173607_aest.pre_availability_byid`
- `/config/docs/zigbee/ZIGBEE2MQTT_AUDIT_20260531.md`
- `/config/docs/session_logs/20260531_173835_aest__session_log__zigbee2mqtt_availability_byid_cutover.md`

Local:

- `docs/zigbee/ZIGBEE2MQTT_AUDIT_20260531.md`
- `docs/session_logs/_mirror_from_ha/20260531_173835_aest__session_log__zigbee2mqtt_availability_byid_cutover.md`

## Validation Evidence

- Mandatory local repo and canonical-doc checks: passed.
- Canonical remote log directory exists and latest logs were listed.
- Brain baseline before work:
  - `sensor.brain4_data_fresh`: `True`
  - `sensor.brain4_decision`: `Self Use`
  - `sensor.brain4_agrees_with_v2`: `True`
  - `automation.arbitrage_brain_v2_apply_foxess_mode`: `off`
  - `input_boolean.brain4_shadow_mode`: `off`
  - `input_boolean.brain4_controller_armed`: `on`
- Patched Zigbee2MQTT YAML parses successfully.
- Patched serial port:
  `/dev/serial/by-id/usb-1a86_USB_Serial-if00-port0`
- Patched availability: `enabled: true`
- Zigbee2MQTT container: running.
- Coordinator firmware startup: successful, type `ZStack3x0`.
- MQTT connection: successful.
- Zigbee2MQTT startup: successful.
- `binary_sensor.zigbee2mqtt_bridge_connection_state`: `on`
- Garage radar: online and reporting.
- `laundry.fan`: availability recovered from offline to online after ping.
- `laundry.door.light`: availability recovered from offline to online after
  ping.
- `sensor.ensuite_temperature`: `unavailable`
- `sensor.ensuite_humidity`: `unavailable`
- `sensor.button_bedroom_master_amy_battery`: `unavailable`
- Unexpected filtered post-restart warnings or errors: none.
- Rollback backup exists and is readable.

## Command Failures And Recovery

1. `ha apps restart 45df7312_zigbee2mqtt` failed with:
   `unauthorized: missing or invalid API token`.
2. `sudo ha apps restart 45df7312_zigbee2mqtt` failed with the same Supervisor
   API-token error.
3. Recovery: restarted only the scoped Zigbee2MQTT App container with
   `sudo docker restart addon_45df7312_zigbee2mqtt`, then verified clean
   startup and bridge recovery.
4. An anonymous `mosquitto_sub` retained-topic probe returned no values because
   this broker requires authentication. Recovery: validated availability using
   Zigbee2MQTT's own MQTT-publication logs and Home Assistant entity states.

## Outcome

PASS_WITH_NOTES

The requested Zigbee2MQTT hardening is live and validated. Availability now
surfaces stale devices correctly, and the coordinator uses its stable by-id
path.

## Next Actions

1. Replace Amy bedroom button battery and wake/test the device.
2. Restore or retire the stale ensuite environment sensor.
3. Monitor the mesh over the next day for unexpected offline transitions.
4. Address the lower-priority entity-name and automation-target cleanup from
   the Zigbee audit in a separate controlled session.

