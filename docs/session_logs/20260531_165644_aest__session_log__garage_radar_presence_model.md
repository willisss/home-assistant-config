# Session Log: Garage Radar Presence Model

## Timestamp

2026-05-31 16:56:44 AEST

## Host / Context

- Operator workspace: `/Users/rich/Documents/New project`
- Live Home Assistant host: `ha` (`192.168.1.9`)
- Home Assistant timezone: `Australia/Brisbane`

## Scope

Integrate the new garage Zigbee2MQTT mmWave radar into the garage Presence
Model, normalize its Home Assistant registry names, expose calibration state
on the Lighting dashboard, and update shared documentation.

## Plan Executed

1. Run the mandatory startup sync baseline and live Brain 4 spot-check.
2. Discover the radar device, sibling entities, existing garage consumers,
   package logic, and Lighting dashboard.
3. Normalize the radar device and entity registry names.
4. Add raw radar occupancy to the fused garage-presence template.
5. Validate configuration, reload templates, and update the Lighting dashboard.
6. Mirror documentation and run post-change validation.

## Actions Performed

1. Confirmed the canonical protocol files, signatures, remote session-log path,
   and Brain 4 baseline were healthy.
2. Found the Tuya `mmWave radar 5.8GHz` Zigbee2MQTT device and all ten sibling
   entities.
3. Confirmed the generated radar IDs had no pre-existing automation, script,
   scene, helper, or dashboard consumers.
4. Renamed the device to `Garage Presence Radar`, assigned it to area
   `garage`, and normalized all ten registry IDs to the
   `garage_presence_radar_*` pattern.
5. Backed up the active package:
   `/config/packages/presence_model.yaml.bak_20260531_165337_aest_garage_radar`
6. Added `binary_sensor.garage_presence_radar_occupancy` as an OR input to
   `binary_sensor.pm_presence_garage`.
7. Ran configuration validation successfully and reloaded templates.
8. Added radar occupancy and illuminance tiles to `/dashboard-lighting/lighting`
   and added their raw values to the garage status markdown.
9. Updated and mirrored the Presence Model operating documentation.

## Failures And Recovery

- The initial remote config search used `rg`, which is not installed on the HA
  SSH host. Re-ran the scoped read-only search with `grep`.

## Files Touched

Remote:

- Updated `/config/packages/presence_model.yaml`
- Added `/config/packages/presence_model.yaml.bak_20260531_165337_aest_garage_radar`
- Updated `/config/docs/lighting/PRESENCE_MODEL.md`
- Updated storage dashboard `/dashboard-lighting/lighting`
- Added `/config/docs/session_logs/20260531_165644_aest__session_log__garage_radar_presence_model.md`

Local:

- Updated `docs/lighting/PRESENCE_MODEL.md`
- Added `docs/session_logs/_mirror_from_ha/20260531_165644_aest__session_log__garage_radar_presence_model.md`

## Validation Evidence

Configuration validation and reload:

```text
Configuration is valid
Successfully reloaded templates
```

Normalized live radar states:

```text
binary_sensor.garage_presence_radar_occupancy = off
sensor.garage_presence_radar_illuminance = 5
number.garage_presence_radar_presence_timeout = 60
number.garage_presence_radar_move_sensitivity = 6
number.garage_presence_radar_move_minimum_range = 50
number.garage_presence_radar_move_maximum_range = 500
number.garage_presence_radar_breath_sensitivity = 5
number.garage_presence_radar_breath_minimum_range = 50
number.garage_presence_radar_breath_maximum_range = 300
```

Presence Model:

```text
binary_sensor.pm_presence_garage = off
sensor.pm_garage_proposed_state = ON_QUIET_WINDOW
sensor.pm_garage_countdown = 8.0
```

`ON_QUIET_WINDOW` immediately after template reload is expected: the fused
presence sensor returned to `off` and the existing quiet-off guardrail began
its normal countdown.

Stale-reference and dashboard checks:

```text
Old generated radar entity IDs: all ENTITY_NOT_FOUND
Active package old generated ID search: none
Lighting dashboard raw radar occupancy tile: present
Lighting dashboard raw radar illuminance tile: present
Remote/local PRESENCE_MODEL.md sha256:
c71387e4d9b7c5f6e8b75b26a07ccd0b59d0feafe4ab55bbee1a0de429b75bb8
```

## Outcome

PASS_WITH_NOTES

The garage radar is integrated into fused Presence Model state, normalized,
documented, and visible on the Lighting dashboard. No light was toggled during
the change.

## Next Actions

1. Walk-test the garage and watch raw radar occupancy, fused presence, and the
   countdown on the Lighting dashboard.
2. Tune the radar range, sensitivity, or presence timeout only if calibration
   shows false positives or missed stationary occupancy.
3. Review existing unrelated HA errors separately: EV offline command retries,
   Adaptive Lighting listener errors, media integration noise, and earlier
   Zigbee2MQTT empty-payload template parsing errors.
