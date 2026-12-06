# Session Log - Garage Dual Radar Shadow Fusion

## Timestamp (AEST)

2026-06-02 13:01:13 AEST

## Host / Context

- Local workspace: `/Users/rich/Documents/New project`
- Remote Home Assistant: `ha` (`192.168.1.9`)
- Scope: Add the second garage mmWave radar to Presence Model shadow fusion,
  expose it on the Lighting dashboard, validate, and preserve documentation.

## Actions Performed

- Ran the required repository, protocol-signature, remote logging-path, and
  Brain 4 baseline checks before changes.
- Confirmed Radar 2 live entities:
  `binary_sensor.sensor_garage_presence_radar2_occupancy` and
  `sensor.sensor_garage_presence_radar2_illuminance`.
- Searched current automation, helper, script, scene, and dashboard consumers.
  Radar 2 had no existing consumers.
- Backed up the live Presence Model package.
- Added Radar 2 occupancy as an additional OR input to
  `binary_sensor.pm_presence_garage`.
- Updated the remote and local Presence Model notes for the dual-radar zone.
- Added Radar 2 occupancy and illuminance tiles to the Garage + Laundry section
  of `/dashboard-lighting/lighting`.
- Updated the dashboard shadow-status markdown to display both radar occupancy
  and lux values.
- Ran Home Assistant configuration validation and reloaded template entities.
- Re-read live state, dashboard cards, deployed YAML references, and history.

## Files Touched

### Remote

- `/config/packages/presence_model.yaml`
- `/config/packages/presence_model.yaml.bak_20260602_125926_dual_radar`
- `/config/docs/lighting/PRESENCE_MODEL.md`
- `/config/docs/lighting/PRESENCE_MODEL.md.bak_20260602_125926_dual_radar`
- `/config/docs/session_logs/20260602_130113_aest__session_log__garage_dual_radar_shadow_fusion.md`
- Storage dashboard `/dashboard-lighting/lighting` via Lovelace API

### Local

- `docs/lighting/PRESENCE_MODEL.md`
- `docs/session_logs/_mirror_from_ha/20260602_130113_aest__session_log__garage_dual_radar_shadow_fusion.md`

## Validation Evidence

- Startup protocol checklist passed: canonical docs and signatures exist,
  `/config/docs/session_logs/` exists, and Brain 4 data was fresh.
- `ha_check_config`: `Configuration is valid`.
- `template.reload`: succeeded.
- Deployed YAML includes:
  `or is_state('binary_sensor.sensor_garage_presence_radar2_occupancy','on')`.
- Radar 2 recorded real occupancy transitions from 2026-06-02 09:40:39 AEST.
- Post-reload states:
  `binary_sensor.garage_presence_radar_occupancy=off`,
  `binary_sensor.sensor_garage_presence_radar2_occupancy=off`,
  `binary_sensor.pm_presence_garage=off`, matching expected OR evaluation.
- Lighting dashboard contains Radar 2 occupancy and illuminance tiles.
- `input_boolean.presence_model_active=off` and
  `automation.pm_mirror_garage_gated=off`; live lighting writers were not
  changed.

## Command Failures And Recovery

- Remote verification first attempted `rg`, which is not installed on the HA
  SSH host. The command fell back to `grep` and verified the references.

## Outcome

PASS_WITH_NOTES

Radar 2 is online, fused into the shadow Presence Model, documented, and
visible on the dashboard. Live lighting control remains unchanged.

## Open Risks

- Presence Model promotion remains blocked by the previously documented stale
  laundry/deck entity references, traced-out semantics, and presence-blind
  maximum-on cap.
- The global template reload emitted existing MQTT-style `value_json` undefined
  errors when payload context was absent. Both radar entities remained healthy;
  investigate separately if those errors recur during ordinary operation.
- Startup baseline observed `sensor.brain4_agrees_with_v2=False`; Brain 4 was
  otherwise fresh and active. Brain v2 remains disabled.

## Next Actions

1. Observe dual-radar shadow behavior through an overnight period.
2. Repair stale Presence Model entity references and traced-out path semantics.
3. Make the garage hard cap presence-aware before any cutover.
