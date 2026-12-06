# Session Log - Garage Zigbee Radar No Occupancy

- Timestamp: 2026-06-08 10:26:51 AEST
- Host/context: Home Assistant host via `ssh ha`; local mirror in `/Users/rich/Documents/New project`
- Scope: Investigate suspected garage Zigbee radar occupancy failure after two radar sensors were added.

## Actions

- Ran the standard HA session startup checks: local repo context, canonical docs, remote session log path, latest remote logs, and live Brain/PM baseline.
- Consulted the Home Assistant best-practices skill and `device-control.md` before live diagnostics.
- Checked old garage radar entity IDs from the 2026-06-02 work. They are no longer present in HA and returned no recent history.
- Enumerated current garage radar entities and controls:
  - `binary_sensor.garage_presence_radar_1_occupancy`
  - `binary_sensor.garage_presence_radar_2_occupancy`
  - `sensor.garage_presence_radar_1_illuminance`
  - `sensor.garage_presence_radar_2_illuminance`
  - matching sensitivity/range/timeout `number.*` controls.
- Checked current live states. Both occupancy sensors were `off`; illuminance values were still changing.
- Checked Zigbee2MQTT service state. Add-on `45df7312_zigbee2mqtt` is running at `2.11.0-1`.
- Sampled Zigbee2MQTT publish logs for both devices. Both devices were publishing fresh payloads, including illuminance, linkquality, range/sensitivity settings, and `occupancy: false`.
- Checked HA history for the current radar entities. Both current occupancy sensors last reported `on` on 2026-06-04 around 14:29 AEST, then returned `off` around 14:30 AEST. No later `on` transition was found in the sampled history.
- Verified live presence-model wiring in `/config/packages/presence_model.yaml`.
- Checked Zigbee2MQTT friendly names and device database metadata.

## Evidence

- Live PM baseline included:
  - `input_boolean.presence_model_active=off`
  - `automation.pm_mirror_garage_gated=on`
  - `binary_sensor.pm_presence_garage=off`
  - `binary_sensor.pm_presence_garage_radar=off`
- Current radar state snapshot:
  - `binary_sensor.garage_presence_radar_1_occupancy=off`
  - `binary_sensor.garage_presence_radar_2_occupancy=off`
  - `sensor.garage_presence_radar_1_illuminance=133`
  - `sensor.garage_presence_radar_2_illuminance=50`
  - both presence timeouts: `60`
  - both move sensitivities: `6`
  - both breath sensitivities: `5`
- Live presence model uses the correct current IDs:
  - `/config/packages/presence_model.yaml:103-104`
  - `/config/packages/presence_model.yaml:111-112`
- Zigbee2MQTT friendly names:
  - `0xa4c1380649a3591d: garage_presence_radar_1`
  - `0xa4c1388a6d1d3ae1: garage_presence_radar_2`
- Zigbee2MQTT database metadata:
  - both devices are mains-powered Tuya `_TZE204_ex3rcdha` / `TS0601`
  - both have `interviewCompleted=true`
  - both have `interviewState=SUCCESSFUL`
  - both had fresh `lastSeen` values at the time of audit.
- Documentation drift found in `/config/docs/lighting/PRESENCE_MODEL.md`: it still documents the old pre-rename entity IDs:
  - `binary_sensor.garage_presence_radar_occupancy`
  - `sensor.garage_presence_radar_illuminance`
  - `binary_sensor.sensor_garage_presence_radar2_occupancy`
  - `sensor.sensor_garage_presence_radar2_illuminance`

## Outcome

- The live HA presence model is not listening to stale radar IDs; it is using the current `_1/_2` occupancy entities.
- The two radar devices are not dead/offline at the Zigbee2MQTT layer. They are alive, interviewed, and publishing fresh non-occupancy data.
- The observed problem is real: both current garage radar occupancy entities have stayed `off` since 2026-06-04 around 14:30 AEST despite the devices continuing to publish.
- This points away from a simple HA template or Zigbee availability fault and toward a detection/configuration/device-state issue: placement/aiming, both sensors not seeing the test area, device firmware stuck reporting false, or unsuitable tuning/range settings.

## Files Touched

- Remote: none during diagnostics.
- Local:
  - `docs/session_logs/_mirror_from_ha/20260608_102651_aest__session_log__garage_zigbee_radar_no_occupancy.md`
- Remote session log to be mirrored to:
  - `/config/docs/session_logs/20260608_102651_aest__session_log__garage_zigbee_radar_no_occupancy.md`

## Command Failures / Recovery

- `sudo file /homeassistant/zigbee2mqtt/database.db` failed because `file` is not installed on the HA host. Recovered by reading the first bytes with `head -c` and grepping the JSON-line database directly.
- `sudo ha addons logs 45df7312_zigbee2mqtt --lines 500` returned `401: Unauthorized` on the bounded log form. Earlier unbounded/sampled log access had already provided current publish evidence, so no config change was needed.

## Recommended Next Actions

- Perform a controlled live walk test while watching:
  - `binary_sensor.garage_presence_radar_1_occupancy`
  - `binary_sensor.garage_presence_radar_2_occupancy`
  - MQTT payloads for `zigbee2mqtt/garage_presence_radar_1` and `_2`.
- If neither sensor flips to `on` during a deliberate walk/stand test in front of each radar, power-cycle or restart the radar devices and repeat.
- If still false, temporarily increase move/breath sensitivity and verify range settings against actual mounting geometry.
- Update `/config/docs/lighting/PRESENCE_MODEL.md` to replace the old radar entity names with the current `_1/_2` names.
