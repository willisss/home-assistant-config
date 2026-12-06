# SmartIR room-sensor audit

- Timestamp: 2026-10-14 07:26:03 AEST
- AI-WRITE-SYNC: marble-gum-ember-5831
- Host/context: Home Assistant workspace and live `home.willisss.com` Core REST API.
- Scope: Read-only verification of every SmartIR climate room's configured temperature and humidity sources.

## Actions performed

1. Compared the five SmartIR `temperature_sensor` and `humidity_sensor` references in the repository and live `/config/configuration.yaml`.
2. Read the corresponding live climate and sensor states, including the min/max source lists for combined sensors. No entity, helper, configuration, or physical device was changed.
3. Checked that the named room sources exist and that each live SmartIR climate exposes the expected current temperature/humidity where a valid source is configured.

## Findings

| Room | Temperature source | Humidity source | Result |
| --- | --- | --- | --- |
| Livingroom | `sensor.sensor_env_living_room_temperature` | `sensor.sensor_env_living_room_humidity` | **Incorrect:** neither configured ID exists. The live Living Room Aqara source is `sensor.sensor_env_livingroom_temperature` / `sensor.sensor_env_livingroom_humidity`; the extra underscore causes `climate.ac_livingroom` to have no current temperature or humidity. |
| Lucia Bedroom | `sensor.temperature_combined_bedroom_lucia` | `sensor.humidity_combined_bedroom_lucia` | **Correct:** the combined temperature source is the Lucia environmental temperature entity; the combined humidity source is the bedroom's humidity entity. |
| TV Room | `sensor.temperature_tv_room` | `sensor.humidity_tv_room` | **Correct:** both direct TV Room sensor entities exist and drive `climate.tv_room`. |
| Office | `sensor.temperature_combined_office` | `sensor.humidity_combined_office` | **Correct:** both min/max helpers aggregate the two Office environmental sensors and drive `climate.ac_office`. |
| Master Bedroom | `sensor.temperature_combined_bedroom_master` | `sensor.humidity_bedroom_master` | **Partially correct:** temperature averages the Amy and Rich Master Bedroom button temperatures. The configured humidity ID does not exist and no Master Bedroom humidity entity is currently registered, so `climate.master_bedroom` has no current humidity. |

## Files touched

- Local: `config/docs/session_logs/20261014_072603_aest__session_log__smartir_sensor_audit.md`
- Remote: `/config/docs/session_logs/20261014_072603_aest__session_log__smartir_sensor_audit.md` (to be mirrored after local validation)

## Validation evidence

- Live configuration and repository configuration use the same five SmartIR sensor references.
- Each valid configured sensor has compatible temperature or humidity units; active climates reflect their configured source values.
- Combined-sensor source lists were read live rather than inferred from entity names.

## Outcome

PASS_WITH_NOTES — two corrective decisions are required before a configuration change: Livingroom can safely use its existing renamed entities; Master Bedroom needs a physical or otherwise approved humidity source, or its invalid humidity reference should be removed.

## Next actions

1. With approval, correct the two Livingroom entity IDs and reload only the climate component.
2. Choose the intended Master Bedroom humidity sensor before changing that room's SmartIR configuration.
