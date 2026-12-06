# Session log — garage radar 2 re-interview

**Timestamp (AEST):** 2026-09-17 19:00:50 AEST
**AI-WRITE-SYNC:** `keystone-radar-voyage-3185`

## Host and scope

- Workspace: `/Users/rich/HomeAssistant`
- Live target: Zigbee2MQTT device `garage_presence_radar_2`
  (`0xa4c1388a6d1d3ae1`)
- Lane: narrow live device operation explicitly requested by the owner
- Work Item: not supplied; no Home Assistant configuration was changed.

## Actions performed

1. Confirmed that Home Assistant exposes no device-specific restart button.
   Restarting the Zigbee2MQTT bridge was deliberately excluded because it would
   interrupt the wider Zigbee network.
2. Sent Zigbee2MQTT's per-device `bridge/request/device/interview` request to
   `garage_presence_radar_2` with transaction `6418`.
3. Zigbee2MQTT accepted the request at 19:00:20 AEST and successfully completed
   the interview at 19:00:21 AEST. The device identified as a supported Tuya
   ZY_HPS01 5.8 GHz mmWave radar.
4. No light, garage-door, automation, sensor threshold, device pairing, or
   Zigbee2MQTT bridge state was changed.

## Files touched

- Local: this session log
- Live: this session log will be mirrored to
  `/config/docs/session_logs/` after commit.

## Validation evidence

- The Home Assistant MQTT publish service returned HTTP 200.
- Zigbee2MQTT logged `Successfully interviewed 'garage_presence_radar_2'` and
  an `ok` response for transaction `6418`.
- Immediately after the interview, the occupancy entity remained `on` with no
  new state timestamp. The radar has therefore not recovered normal vacancy
  detection.

## Outcome

**PASS_WITH_NOTES.** The requested per-device bounce completed, but did not
clear the false/stale occupancy state. Zigbee connectivity is healthy.

## Next actions

1. Physically power-cycle the Radar 2 sensor, then observe an occupied-to-vacant
   transition with the garage empty.
2. If it remains latched after a power-cycle, inspect its field of view and
   tune or replace the sensor under a linked production work item.
3. Do not rely on automatic garage lighting until the hard-cap/radar failure
   has been repaired and verified; use the documented manual Hold procedure.
