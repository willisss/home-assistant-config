# Session log — Zigbee2MQTT device availability

**Timestamp (AEST):** 2026-10-13 21:48:11 AEST
**AI-WRITE-SYNC:** `harbor-thistle-orbit-5186`

## Host and scope

- Workspace: `/Users/rich/HomeAssistant`
- Live target: `/homeassistant/zigbee2mqtt/configuration.yaml`
- Work Item: Azure Boards #442 — Zigbee2MQTT: enable ISO 8601 Last seen timestamps
- Owner: Rich
- Lane: production configuration change; enables Zigbee2MQTT reachability monitoring only.

## Actions performed

1. Confirmed the live and mirrored Zigbee2MQTT configurations were byte-identical and that availability was absent (disabled).
2. Added `availability.enabled: true`, retaining Zigbee2MQTT's documented defaults: active devices time out after 10 minutes and passive devices after 1,500 minutes (25 hours).
3. Preserved the existing `advanced.last_seen: ISO_8601` setting.
4. Created the pinned live rollback copy `/homeassistant/zigbee2mqtt/backups_pinned/configuration_pre_availability_20261013_214811.yaml` before editing.
5. Restarted only the Zigbee2MQTT app through the Supervisor API. No device commands, pairing, Home Assistant Core restart, or custom availability timeouts were applied.

## Files touched

- Local: `config/zigbee2mqtt/configuration.yaml`
- Local: this session log
- Live: `/homeassistant/zigbee2mqtt/configuration.yaml`
- Live rollback artifact: `/homeassistant/zigbee2mqtt/backups_pinned/configuration_pre_availability_20261013_214811.yaml`
- Live: this session log mirrored to `/config/docs/session_logs/20261013_214811_aest__session_log__zigbee_availability.md`

## Validation evidence

- Ruby YAML parsing confirmed both `availability.enabled: true` and the existing `advanced.last_seen: ISO_8601`.
- `git diff --check` passed for the intended-state configuration.
- The Supervisor accepted the Zigbee2MQTT restart with HTTP 200.
- Home Assistant reported `binary_sensor.zigbee2mqtt_bridge_connection_state = on` after restart.
- Live and mirrored Zigbee2MQTT configurations were byte-identical after deployment.
- The rollback artifact exists.

## Rollback

Restore the pinned pre-change configuration file to `/homeassistant/zigbee2mqtt/configuration.yaml`, then restart only the Zigbee2MQTT app and confirm the bridge is on.

## Outcome

**PASS.** Zigbee2MQTT device availability is enabled with supported defaults.

## Next actions

1. Observe normal device reports and the availability states over the next day, especially battery-powered devices on their ordinary wake-up cadence.
2. Change per-device or global availability timeouts only after reviewing actual false-offline behavior.
