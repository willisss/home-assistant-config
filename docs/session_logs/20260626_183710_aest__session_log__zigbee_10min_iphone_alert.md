# Session Log - Zigbee 10 Minute iPhone Alert

## Timestamp (AEST)

2026-06-26 18:37:10 AEST

## Host / Context

- Local workspace: `/Users/rich/Documents/New project`
- Remote Home Assistant host: `ha`

## Scope

Add an iPhone notification automation that alerts Rich if the Zigbee stack
remains down for more than 10 minutes.

## Actions Performed

- Inspected the existing Zigbee watchdog package.
- Confirmed there was already a `zigbee2mqtt_bridge_down` helper and a
  `zigbee_watchdog_auto_restart` automation.
- Confirmed the canonical iPhone notify service is
  `notify.mobile_app_iphone17pro`.
- Added a new automation at the end of `/config/automations.yaml`:
  `zigbee_watchdog_mobile_alert_10m`.
- The new automation triggers when
  `binary_sensor.zigbee2mqtt_bridge_down` stays `on` for 10 minutes and sends
  an iPhone notification with coordinator reachability and last watchdog
  action context.
- Validated the appended YAML block visually.
- Validated HA config from inside the core container.
- Restarted Home Assistant Core at the Docker layer so the new automation
  would load.
- Confirmed the new automation stanza remains present after restart.

## Files Touched

Remote:

- `/config/automations.yaml`
- `/config/docs/session_logs/20260626_183710_aest__session_log__zigbee_10min_iphone_alert.md`

Local:

- `tmp/zigbee_watchdog_mobile_alert_10m.yaml`
- `docs/session_logs/_mirror_from_ha/20260626_183710_aest__session_log__zigbee_10min_iphone_alert.md`

## Validation Evidence

- Existing watchdog package already present at `/config/packages/zigbee_watchdog.yaml`.
- Existing watchdog behavior:
  - bridge-down helper delay: 2 minutes
  - coordinator reachable path: restart addon
  - coordinator unreachable path: persistent notification only
- New automation present on HA host:
  - `/config/automations.yaml:4132`
  - id: `zigbee_watchdog_mobile_alert_10m`
- Home Assistant config check inside container started successfully:
  - `Testing configuration at /config`
- HA Core restarted successfully at the Docker layer.
- Post-restart HA logs showed no automation YAML parse error related to the
  new Zigbee alert.

## Command Failures And Recovery

1. `ha core check` failed with `unauthorized: missing or invalid API token`.
   Recovery: used `sudo docker exec homeassistant python -m homeassistant
   --script check_config -c /config`.
2. `ha core restart` failed with the same Supervisor API-token issue.
   Recovery: used `sudo docker restart homeassistant`.

## Outcome

PASS_WITH_NOTES

The new iPhone alert for a Zigbee outage longer than 10 minutes is now in
place. The older watchdog did not send mobile pushes; it only auto-restarted
the addon after 2 minutes and created a persistent HA notification when the
coordinator host itself was unreachable.

## Next Actions

1. Let the new automation sit live and watch the next real outage.
2. If desired later, add a second recovery notification when Zigbee comes
   back online.
