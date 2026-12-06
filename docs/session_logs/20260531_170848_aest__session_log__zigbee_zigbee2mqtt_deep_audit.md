# Session Log - Zigbee And Zigbee2MQTT Deep Audit

## Timestamp (AEST)

2026-05-31 17:08:48 AEST

## Host / Context

- Local workspace: `/Users/rich/Documents/New project`
- Remote Home Assistant host: `ha` (`192.168.1.9`)
- Git branch: `main`
- Starting HEAD: `96a2ebabfd731609c13fd090c09d38ff644a972e`

## Scope

Read-only deep audit of the live Home Assistant Zigbee stack, Zigbee2MQTT App,
Mosquitto integration, coordinator configuration, mesh state, logs, selected
Home Assistant entities, and Zigbee-driven automation patterns.

## Actions Performed

- Ran the mandatory session-sync baseline checklist sections A-E.
- Loaded the Home Assistant best-practices guidance for Zigbee and automation
  device control.
- Confirmed that ZHA has no entries and that Zigbee2MQTT is the sole Zigbee
  stack.
- Inspected Zigbee2MQTT and Mosquitto App health, MQTT integration health,
  bridge entities, coordinator serial path, coordinator backup metadata, mesh
  database summary, selected live entity states, topology diagnostics, recent
  Zigbee2MQTT logs, entity registry inconsistencies, and Zigbee-driven
  automation patterns.
- Checked current official Zigbee2MQTT documentation for device availability,
  stable serial paths, and radio-stability guidance.
- Wrote a persistent local and remote Zigbee2MQTT audit note.
- Made no live Home Assistant or Zigbee2MQTT runtime configuration changes.

## Files Touched

Remote:

- `/config/docs/zigbee/ZIGBEE2MQTT_AUDIT_20260531.md`
- `/config/docs/session_logs/20260531_170848_aest__session_log__zigbee_zigbee2mqtt_deep_audit.md`

Local:

- `docs/zigbee/ZIGBEE2MQTT_AUDIT_20260531.md`
- `docs/session_logs/_mirror_from_ha/20260531_170848_aest__session_log__zigbee_zigbee2mqtt_deep_audit.md`

## Validation Evidence

- Sync checklist A-C: passed locally.
- Remote canonical session-log directory exists and latest logs were listed.
- Brain baseline spot-check passed:
  - `sensor.brain4_data_fresh`: `True`
  - `sensor.brain4_decision`: `Self Use`
  - `sensor.brain4_agrees_with_v2`: `True`
  - `automation.arbitrage_brain_v2_apply_foxess_mode`: `off`
  - `input_boolean.brain4_shadow_mode`: `off`
  - `input_boolean.brain4_controller_armed`: `on`
- Zigbee2MQTT App: started, watchdog enabled, no available App update.
- Mosquitto App: started.
- Zigbee2MQTT bridge connection: `on`.
- Mesh database: `40` rows including coordinator, `20` routers, `19` end
  devices, no incomplete interviews.
- Coordinator backup exists and reports channel `11` with `40` devices.
- Newly paired garage radar completed interview and reports successfully.
- Immediate attention items:
  - `button.bedroom.master.amy`: battery `6%`, silent about `178h`
  - `laundry.fan`: router silent about `27h`, last LQI `14`
  - `sensor.env.bathroom.ensuite`: silent about `7902h`, HA states `unknown`
- Recent filtered logs show two OTA `MAC_NO_ACK` responses for Rich's bedroom
  button and topology-map routing-table errors for four Tuya routers. No
  evidence of widespread mesh failure.
- Sensitive Zigbee2MQTT configuration and backup files are mode `644`.
- Adapter is configured as `/dev/ttyUSB0`; stable host path
  `/dev/serial/by-id/usb-1a86_USB_Serial-if00-port0` exists.

## Command Failures And Recovery

1. An initial shell summary parser failed with `zsh:14: parse error near ')'`.
   It was rerun using a safer YAML parser and completed successfully.
2. A file-permissions inventory attempted BusyBox `find -printf`, which is not
   supported on the HA host. It was rerun with explicit `stat -c` calls and
   completed successfully.
3. An early configuration redaction attempt was insufficient for multiline
   mesh-key data. Subsequent configuration inspection was summary-only and no
   sensitive values were copied into documentation or the final report.

## Outcome

PASS_WITH_NOTES

The Zigbee mesh is operational and structurally sound. No runtime changes were
made. Three devices need attention, and a staged hardening plan is documented.

## Next Actions

1. Replace Amy bedroom button battery and live-test the button automation.
2. Restore or retire `laundry.fan`.
3. Restore or remove the stale ensuite environment sensor.
4. Schedule a controlled Zigbee2MQTT maintenance window to enable availability
   checks and migrate the coordinator port to `/dev/serial/by-id/...`.
5. Review UniFi 2.4 GHz channel placement and coordinator physical placement.
6. Perform a surgical Home Assistant entity-name, area, and automation-target
   cleanup after confirming ambiguous physical locations.

