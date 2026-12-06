# Session log — EV threshold overlap retest

**Date:** 2026-07-23 12:18 AEST  
**Scope:** temporarily widen the live EV cheap-price gate and retry the supervised
battery/EV overlap test  
**Config change:** none  
**Final actuation state:** fully restored

## Request and boundary

The user authorised changing the EV cheap-charge threshold temporarily, running
the test, and restoring it. The only runtime controls touched were:

- `input_number.ev_cheap_charge_price`
- `switch.eva_charge`
- `button.eva_wake` through the existing EV apply automation
- a read-only `homeassistant.update_entity` refresh of Tesla Fleet entities

Brain4 remained `Auto` / `Self Use` throughout this retest. Neither
`input_number.brain4_charge_kw` nor the Fox work mode was changed because
physical EV current was never established. No file, `.storage` entry, durable
default, hardware import limit or shadow consumer was changed. File backup,
config validation and reload were therefore not applicable.

## Evidence

Baseline at approximately 12:12 AEST:

- Amber import price $0.08/kWh; EV threshold $0.06/kWh
- EV plugged, car SoC 45%, `Charge - below reserve`
- effective current 0 A: blocked because $0.08 > $0.06
- Brain4 `Self Use`, grid import 0.011 kW, battery SoC 57%

At 12:13:14 the threshold was changed to $0.10/kWh. The normal control law
immediately changed to `ALLOW cheap-grid` and emitted 16 A; the existing apply
automation correctly clamps this to the runtime charger maximum of 15 A.

The normal start path did not complete successfully:

- the apply automation remained active in its wake wait;
- TeslaMate reported the car `online` from 12:13:30;
- Tesla Fleet's `binary_sensor.eva_status` remained `off`;
- the automation was retriggered at 12:13:58 by the effective-current entity and
  again at the 12:15 time-pattern trigger while still active (`mode: restart`);
- no physical current or load appeared.

A read-only Fleet entity refresh at 12:16 caused `binary_sensor.eva_status` to
change to `on` and corrected the optimistic `switch.eva_charge` state back to
`off`. With both TeslaMate and Fleet then confirming the awake car, one direct
15 A start request was issued at 12:16:49. The switch acknowledged `on`, but the
physical acceptance signals still remained:

- `sensor.eva_teslamate_charger_actual_current`: 0 A
- `sensor.eva_teslamate_charger_power`: 0 kW
- `sensor.eva_charger_current`: 0 A
- `sensor.eva_charger_power`: 0 kW
- native Fox load approximately 0.41 kW, with no EV-sized step

The overlap test was therefore aborted before force charging the home battery.
The result is not evidence about concurrent battery/EV capacity; it is evidence
that the current Tesla start-control/readback path can acknowledge a request
without starting a physical charge.

## Restoration

At 12:17:32:

- `switch.eva_charge` returned to `off`
- `input_number.ev_cheap_charge_price` returned to $0.06/kWh
- effective EV current returned to 0 A with the expected protect-battery reason
- EV smart charging remained `on`; current setting remained 15 A
- Brain4 remained `Auto` / `Self Use`; charge setting remained 9.9 kW
- measured EV current/power remained zero
- final grid import was 0.009 kW

## Follow-up

Before another overlap test or a dynamic cheap-price threshold can actuate, the
EV start path needs a focused read-only trace and then a separately approved fix.
In particular, test whether attribute-only effective-current updates restart the
60-second wake wait, and capture the Tesla Fleet command response/error rather
than treating the optimistic switch state as success. Physical current and the
native Fox load step must remain the acceptance criteria.

A future dynamic threshold is feasible, but it should first be an isolated
shadow based on ranked price, required EV energy, departure deadline, battery
state and shared grid headroom. It must not become a new actuator or bypass the
existing EV guard until the start path and combined-load test are proven.
