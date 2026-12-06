# Session log — EV voltage shadow and Tesla recent-alert path

Date: 2026-07-24 15:50 AEST  
Live host: Home Assistant Core 2026.7.3  
Scope: TeslaMate voltage exposure, read-only voltage-sag shadow, recent-alert
consumer feasibility and documentation

## Delivered live

1. Published a retained MQTT discovery definition for
   `teslamate/cars/1/charger_voltage`.
2. Created `sensor.eva_teslamate_charger_voltage` on the existing
   `Eva (TeslaMate)` MQTT device.
3. Created two config-flow template sensors:
   - `sensor.ev_charging_supply_voltage_shadow`;
   - `sensor.ev_circuit_voltage_drop_shadow`.
4. Created two native threshold helpers:
   - `binary_sensor.ev_low_supply_voltage_shadow`;
   - `binary_sensor.ev_circuit_voltage_drop_high_shadow`.
5. Created OR group `binary_sensor.ev_voltage_sag_shadow`.

There is no automation, command, notification, Tesla write, inverter write or
Brain4 decision consumer in this chain.

## Gates and thresholds

Derived measurements are available only when:

- `binary_sensor.teslamate_running` is on;
- TeslaMate actual current is at least 5 A;
- charger voltage is 150–270 V; and
- for the drop calculation, Fox grid voltage is 180–270 V.

Warnings:

- car voltage on below 210 V, off above 212 V;
- Fox-to-car drop on above 10 V, off below 8 V.

The car was idle at deployment. Raw TeslaMate voltage was `unknown` pending the
next topic publication; derived sensors were `unavailable` and threshold/group
state was `unknown`. This is the intended fail-closed observational state.

## Validation

- MQTT discovery entity exists with unique ID
  `teslamate_eva_charger_voltage` and is attached to device identifier
  `teslamate_car_1`.
- All five helpers are loaded config entries with their expected source entity,
  threshold and group membership.
- `homeassistant.check_config` completed successfully.
- No restart was required.
- The temporary YAML MQTT definition was removed from live and local config to
  avoid a duplicate unique ID at the next restart; retained MQTT discovery is
  the sole owner.

## Recent-alert investigation

Tesla documents `GET /api/1/vehicles/{vin}/recent_alerts`. HA Core does not
expose it, but HA 2026.7 pins `tesla-fleet-api==1.7.6`, which contains
`VehicleFleet.recent_alerts()`. HA's loaded Tesla Fleet config entry retains
that authenticated client in `entry.runtime_data.vehicles[*].api`.

A small local custom integration can therefore reuse HA-managed OAuth without
reading tokens or creating a second Tesla application. Direct REST YAML is the
wrong boundary because it cannot reuse the managed OAuth refresh session.

No alert consumer was installed in this pass. The recommended next
implementation is an observation-only custom integration with bounded state,
new-alert deduplication, conservative/event-aware polling, no vehicle wake and
no command methods. It must first capture the real `PCS_a053`/`PCS_a054` payload
schema before any automatic 20% amperage derate is considered.

## Documentation updated

- `docs/brain_v4/ev-voltage-alert-observability.md`
- `docs/brain_v4/CURRENT_STATE.md`
- `docs/brain_v4/OPERATING_RUNBOOK.md`
- `docs/brain_v4/HELPER_INVENTORY.md`
- `docs/brain_v4/ev-amperage-modulation-design.md`
- `docs/brain_v4/ev-reserve-recovery-shadow-design.md`
- `docs/START_HERE.md`
- `scripts/brain4_load_profile.py` explanatory header

