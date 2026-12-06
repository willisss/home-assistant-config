# Session log — Zigbee2MQTT bridge restart for garage radar recovery

**Timestamp (AEST):** 2026-09-17 19:07:12 AEST
**AI-WRITE-SYNC:** `copper-radar-helm-9472`

## Host and scope

- Workspace: `/Users/rich/HomeAssistant`
- Live target: Zigbee2MQTT bridge restart, explicitly authorised by the owner
  as a power-blip-equivalent attempt to recover Garage Presence Radar 2.
- Lane: live device-infrastructure operation; no configuration deployment.
- Work Item: not supplied.

## Actions performed

1. Pressed `button.zigbee2mqtt_bridge_restart` through Home Assistant.
2. Zigbee2MQTT stopped cleanly at 19:05:56 AEST and resumed at 19:06:26 AEST;
   its logs report `Zigbee2MQTT started!` with the existing coordinator state
   resumed.
3. Confirmed that `garage_presence_radar_2` (`0xa4c1388a6d1d3ae1`) is online
   and publishing fresh occupancy reports after the restart.
4. Issued no light, garage-door, sensor-setting, pairing, or configuration
   service call. Existing presence automation reacted to the fresh radar events
   and turned the three garage circuits on; they were intentionally left on.

## Files touched

- Local: this session log
- Live: this session log will be mirrored to
  `/config/docs/session_logs/` after commit.

## Validation evidence

- The Home Assistant button press returned HTTP 200.
- The bridge published its `online` state and all queried entities recovered
  from `unavailable`.
- Radar 2 received a new Home Assistant state timestamp at 19:06:52 AEST and
  alternated between `on` and `off` several times thereafter. The prior
  multi-hour stuck state was cleared.
- The bridge recovered the radar's live `presence_timeout` as `0` seconds,
  whereas it had reported `10` before the restart. This produces rapid
  occupancy flapping and is an unresolved settings/behaviour defect.
- At verification, `input_boolean.garage_lights_cap_lockout=off`, proposed
  state was `ON`, and ceiling, bench, and bikes garage circuits were on.

## Outcome

**PASS_WITH_NOTES.** The bridge power-blip-equivalent recovered Radar 2 from
its continuous stale state and restored active reporting. The 0-second timeout
and rapid occupancy flapping require a separately authorised sensor-setting
repair; the garage lights remain on for safety.

## Next actions

1. Decide whether to restore Radar 2's presence timeout to 10 seconds, then
   verify actual vacancy behaviour with the garage empty.
2. Keep garage lights on or use the documented manual Hold procedure until
   flapping is resolved; do not rely on the current automatic timeout.
3. Link the repair to an Azure Boards Work Item before changing device settings
   or presence-model logic.
