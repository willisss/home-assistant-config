# Session Log: 20260528_071500_aest — Brain4 Freshness + Lighting Shadow Entity Sync

## Summary
Applied two spec/protocol-aligned fixes and synchronized local/remote HA files:

1. Brain4 SIM↔IRL parity: replaced stale `sensor.fox_rpower` freshness input with stable `sensor.fox_grid_net_power`.
2. Lighting shadow/dashboard: reconciled Home Assistant generated entity IDs for garage traced/person/laundry-door-light references.

All changes preserved safety protocols:
- Brain4 remains governed by existing shadow/live gates.
- Presence model remains shadow-only (`presence_model_active=off`, mirror automations off).
- No light/switch control service calls were issued during lighting fixes.

## Brain4 Fix

### Problem
`sensor.brain4_data_fresh` was repeatedly false due to stale `sensor.fox_rpower`, causing:

- `sensor.brain4_reason = SAFE_HOLD stale=sensor.fox_rpower~...`
- SIM↔IRL parity drift despite the live model otherwise matching spec inputs.

### Change
File: `ha/brain4_shadow.yaml` and live `/config/packages/brain4_shadow.yaml`

Updated Brain4 Data Fresh source list from:

- `sensor.fox_rpower`

to:

- `sensor.fox_grid_net_power`

in both:
- state freshness check
- `stale_entities` attribute

### Validation
After deploy + `template.reload`:

- `sensor.brain4_data_fresh = True`
- `stale_entities = ""`
- `sensor.brain4_reason = HOLD_SHADOW ...`

Local/remote SHA256 matched for `brain4_shadow.yaml`:

`17913b1051fffdce2fcdf5abb326b54a210aad97379dead6429dd9da0f25a722`

## Lighting Shadow Fix

### Problem
Presence model local/live package created trace binary sensors with HA-generated entity IDs:

- `binary_sensor.pm_traced_garage_to_outside_via_laundry_deck`
- `binary_sensor.pm_traced_outside_to_garage_via_driveway`

but garage proposal/countdown logic referenced the intended-short names:

- `binary_sensor.pm_traced_out_of_garage`
- `binary_sensor.pm_traced_into_garage`

This made `sensor.pm_garage_proposed_state` report `traced_out: unknown`.

### Change
File: `ha/presence_model.yaml` and live `/config/packages/presence_model.yaml`

Updated garage traced-out references to:

- `binary_sensor.pm_traced_garage_to_outside_via_laundry_deck`

### Validation
After deploy + `template.reload` and `automation.reload`:

- `sensor.pm_garage_proposed_state = OFF_QUIET`
- `traced_out = off`
- `sensor.pm_garage_countdown = 8.0`
- `sensor.pm_deck_countdown = 6.0`
- `input_boolean.presence_model_active = off`
- `automation.pm_mirror_garage_gated = off`
- `automation.pm_mirror_deck_gated = off`

Local/remote SHA256 matched for `presence_model.yaml`:

`c3bbb64ad57c24296f873c0cf0d352a53ce18d9c0ab3e091e9633eb30ddb50eb`

## Lighting Dashboard Fix

### Problem
Dashboard `/dashboard-lighting/lighting` still referenced missing entities:

- `binary_sensor.pm_traced_out_of_garage`
- `binary_sensor.pm_vehicle_in_garage`
- `switch.0xa4c138ec66651cd3`

### Change
File: `ha/storage/lovelace.dashboard_lighting.json` and active Lovelace config for `url_path=dashboard-lighting`

Updated to live entity IDs:

- `binary_sensor.pm_traced_garage_to_outside_via_laundry_deck`
- `binary_sensor.pm_vehicle_likely_in_garage`
- `switch.laundry_door_light`

Important: editing `/homeassistant/.storage/lovelace.dashboard_lighting` alone did not update HA's served in-memory dashboard. The active dashboard was updated through HA WebSocket API:

- `lovelace/config` with `url_path=dashboard-lighting`
- `lovelace/config/save` with corrected config

### Validation
Served Lovelace config after save:

- bad refs: `[]`
- new refs present:
  - `binary_sensor.pm_traced_garage_to_outside_via_laundry_deck`
  - `binary_sensor.pm_vehicle_likely_in_garage`
  - `switch.laundry_door_light`

Local and remote dashboard JSON are semantically equal after update.

## Garage Frigate Person Sensor Context
48h comparison for garage automation buildout:

- raw garage motion on-events: 373
- `binary_sensor.garage_person_detected`: 9
- `binary_sensor.garage_person_occupancy`: 92
- `binary_sensor.inside_garage_person_occupancy`: 78
- fused `binary_sensor.pm_presence_garage`: 125
- motion events with person signal within ±30s: 73
- motion events without person signal within ±30s: 300

Conclusion: for deck/laundry/garage lighting, keep motion as fast trigger and use Frigate person/occupancy as confidence/extension, not as the sole movement source.

## Current Sync Status
Verified synced locally/remotely:

- `ha/brain4_shadow.yaml` ↔ `/config/packages/brain4_shadow.yaml`
- `ha/presence_model.yaml` ↔ `/config/packages/presence_model.yaml`
- `ha/storage/lovelace.dashboard_lighting.json` ↔ active served Lovelace config for `/dashboard-lighting/lighting`

## Backups Created on HA
- `/config/packages/presence_model.yaml.bak_presence_fix`
- `/homeassistant/.storage/lovelace.dashboard_lighting.bak_entity_fix`
- existing Brain4 backup attempt produced `/config/packages/brain4_shadow.yaml.bak_` before final install; live file is verified synced.

## Next Steps
- Let lighting shadow continue soaking with corrected trace/dashboard references.
- Re-run Brain4 parity after 24-48h; stale-`fox_rpower` historical mismatches should stop increasing and roll out of the 7d window.
- For lighting promotion, first reconcile/disable legacy garage/deck automations before enabling mirror automations.
