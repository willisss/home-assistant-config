# EV Voltage and Tesla Alert Observability

**Status:** live read-only voltage shadow deployed 2026-07-24. No Tesla,
charger, inverter, or Brain4 actuator consumes these entities.

## 1. TeslaMate charger voltage

TeslaMate already publishes:

```text
teslamate/cars/1/charger_voltage
```

Its existing Home Assistant discovery set did not expose that topic. A retained
MQTT discovery record now creates:

```text
sensor.eva_teslamate_charger_voltage
```

The entity is attached to the existing `Eva (TeslaMate)` MQTT device and carries
voltage device/state classes. The discovery configuration topic is:

```text
homeassistant/sensor/teslamate_eva_charger_voltage/config
```

The raw state may remain `unknown` while the car is idle until TeslaMate next
publishes `charger_voltage`. That is expected. Do not substitute Fleet
`sensor.eva_charger_voltage`: it has reported an impossible 2 V while
disconnected and is asynchronous relative to TeslaMate current.

The retained discovery payload is reproducible as:

```json
{
  "name": "Charger Voltage",
  "unique_id": "teslamate_eva_charger_voltage",
  "default_entity_id": "sensor.eva_teslamate_charger_voltage",
  "state_topic": "teslamate/cars/1/charger_voltage",
  "device_class": "voltage",
  "state_class": "measurement",
  "unit_of_measurement": "V",
  "suggested_display_precision": 1,
  "value_template": "{{ value | float }}",
  "device": {
    "identifiers": ["teslamate_car_1"],
    "name": "Eva (TeslaMate)",
    "manufacturer": "TeslaMate",
    "model": "TeslaMate MQTT"
  }
}
```

## 2. Live shadow chain

The derived entities are native Home Assistant config-flow helpers:

| Entity | Type | Meaning |
|---|---|---|
| `sensor.ev_charging_supply_voltage_shadow` | template sensor | TeslaMate charger voltage, available only when TeslaMate is running, actual current is at least 5 A, and voltage is plausible |
| `sensor.ev_circuit_voltage_drop_shadow` | template sensor | signed `Fox grid voltage - TeslaMate charger voltage`, with the same current/liveness gates and plausible Fox voltage |
| `binary_sensor.ev_low_supply_voltage_shadow` | threshold | on below 210 V; clears above 212 V |
| `binary_sensor.ev_circuit_voltage_drop_high_shadow` | threshold | on above 10 V drop; clears below 8 V |
| `binary_sensor.ev_voltage_sag_shadow` | binary-sensor group | on when either threshold is on |

The threshold helper boundary values are deliberately expressed with 1 V
hysteresis:

- low-supply helper: `lower=211`, `hysteresis=1`;
- circuit-drop helper: `upper=9`, `hysteresis=1`.

This is an evidence collector, not a certified electrical protection device.
While the car is idle or a source is invalid the chain reports
`unknown`/`unavailable`, not a false `off`.

The two alert modes are intentionally distinct:

1. **site/service sag:** both Fox and car voltage may fall together, so the
   absolute car-voltage threshold catches it;
2. **downstream EV-branch drop:** Fox remains materially higher than the car, so
   the difference threshold catches it.

No debounce or automatic amperage reduction is active yet. The first natural
post-deployment charge is the canary for sample timing, false positives and
threshold duration.

## 3. Tesla recent-alerts feasibility

Tesla Fleet API officially exposes:

```text
GET /api/1/vehicles/{vin}/recent_alerts
```

Home Assistant Core's Tesla Fleet integration does not create an entity for it.
However, HA 2026.7 uses `tesla-fleet-api==1.7.6`, whose existing
`VehicleFleet.recent_alerts()` method implements the endpoint. The loaded Tesla
Fleet config entry also keeps each authenticated `VehicleFleet` client in
`entry.runtime_data.vehicles[*].api`.

Therefore a small local read-only consumer is technically feasible without:

- copying or exposing the OAuth access/refresh token;
- registering a second Tesla application;
- adding a second command path; or
- deploying the full public Fleet Telemetry server.

The safest implementation boundary is a tiny custom integration that depends on
`tesla_fleet`, reuses that loaded client, and exposes only bounded/latest alert
metadata. It should:

- never call `wake_up` or any command;
- poll only at a conservative cadence and/or while a real charge is active;
- emit a new-alert event keyed by stable alert identity;
- keep the latest code/timestamp in state and avoid storing an unbounded raw
  alert list in entity attributes;
- treat OAuth/API/rate-limit failures as unavailable, not healthy;
- remain observation-only until real `PCS_a053`/`PCS_a054` payloads establish the
  exact schema and timestamps; and
- be isolated from the future amperage derate until replay and a supervised
  canary prove its semantics.

This consumer was investigated but not installed in this pass. Direct REST YAML
is rejected because it cannot safely reuse HA's managed OAuth session, while a
separate bearer token would duplicate credentials and refresh logic.
