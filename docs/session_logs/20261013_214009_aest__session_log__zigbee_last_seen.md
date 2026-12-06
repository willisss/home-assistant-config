# Session log — Zigbee2MQTT Last seen timestamps

**Timestamp (AEST):** 2026-10-13 21:40:09 AEST
**AI-WRITE-SYNC:** `horizon-grove-lantern-2618`

## Host and scope

- Workspace: `/Users/rich/HomeAssistant`
- Live target: `/homeassistant/zigbee2mqtt/configuration.yaml`
- Work Item: Azure Boards #442 — Zigbee2MQTT: enable ISO 8601 Last seen timestamps
- Owner: Rich
- Lane: production configuration change; publishes observability metadata only.

## Actions performed

1. Confirmed the live and mirrored Zigbee2MQTT configurations were byte-identical and that `advanced.last_seen` was absent.
2. Added the supported `advanced.last_seen: ISO_8601` setting to both the intended-state and live configuration.
3. Created the pinned live rollback copy `/homeassistant/zigbee2mqtt/backups_pinned/configuration_pre_last_seen_20261013_214009.yaml` before editing.
4. Restarted only the Zigbee2MQTT app through the Supervisor API. No device commands, pairing, availability-timeout changes, or Home Assistant Core restart occurred.

## Files touched

- Local: `config/zigbee2mqtt/configuration.yaml`
- Local: this session log
- Live: `/homeassistant/zigbee2mqtt/configuration.yaml`
- Live rollback artifact: `/homeassistant/zigbee2mqtt/backups_pinned/configuration_pre_last_seen_20261013_214009.yaml`
- Live: this session log mirrored to `/config/docs/session_logs/20261013_214009_aest__session_log__zigbee_last_seen.md`

## Validation evidence

- Ruby YAML parsing confirmed `advanced.last_seen` is exactly `ISO_8601`.
- `git diff --check` passed for the intended-state configuration.
- The Supervisor accepted the Zigbee2MQTT restart with HTTP 200.
- Home Assistant reported `binary_sensor.zigbee2mqtt_bridge_connection_state = on` after restart.
- Live and mirrored Zigbee2MQTT configurations were byte-identical after deployment.
- The rollback artifact exists. Existing device states may not gain a `last_seen` field until their next normal Zigbee message is received.

## Recovery note

- The initial session-log mirror attempt used SCP, but the SSH add-on does not expose an SCP subsystem. No live configuration was affected.
- Recovered by mirroring this exact log through the supported SSH write path. The add-on lacks `shasum`, so the remote-copy check uses its available `sha256sum` utility before the path-scoped commit is amended.

## Rollback

Restore the pinned pre-change configuration file to `/homeassistant/zigbee2mqtt/configuration.yaml`, then restart only the Zigbee2MQTT app and confirm the bridge is on.

## Outcome

**PASS_WITH_NOTES.** Zigbee2MQTT now publishes ISO 8601 Last seen data. Confirm individual device display values as devices next report.

## Next actions

1. Check a mains-powered device after its next routine report, then a battery device after its next wake-up, to confirm the frontend renders a timestamp.
2. Do not change `availability` timeouts unless a separate availability-policy change is requested.
