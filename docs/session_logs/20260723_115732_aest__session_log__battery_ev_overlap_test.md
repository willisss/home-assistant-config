# Session log — supervised battery/EV overlap test

**Date:** 2026-07-23 11:57 AEST  
**Scope:** reversible live test of Fox force charging and EV charging coordination  
**Config change:** none  
**Final actuation state:** fully restored

## Request and safety boundary

The user approved testing the claim that the EV charger, installed downstream / in
line with the inverter, can operate alongside battery grid charging. The test did
not change YAML, helpers' durable defaults, the 10 kW Brain4 policy cap, the Fox
14.5 kW import limit, or any shadow consumer. No `.storage` file was edited.

The runtime entities deliberately touched were:

- `input_boolean.ev_smart_charging_enabled`
- `input_select.brain4_manual_override`
- `number.eva_charge_current`
- `switch.eva_charge`
- `button.eva_wake`

Pre-test values were saved from live state: EV smart `on`, manual override `Auto`,
EV current 15 A, EV switch `off`, Fox mode `Self Use`. Because no config file was
changed, file backup, config validation and domain reload were not applicable.

## Procedure and evidence

1. Paused the EV smart apply path so it could not fight the supervised commands.
2. Selected manual `Force Charge`. Fox entered that mode at 11:51:09.
3. Before EV draw, measured grid import reached 11.693 kW with PV 2.625 kW,
   native load 3.433 kW and `fox_invbatpower` -10.887 kW. This exceeded Brain4's
   10 kW policy target while remaining below the Fox 14.5 kW import setting.
4. Set the EV request to 6 A, woke the car, and issued charge requests. Because
   `switch.eva_charge` optimistically read `on` while measured current remained
   zero, an explicit off/on cycle was also tried after TeslaMate reported the car
   online.
5. Physical acceptance signals never showed charging:
   `eva_teslamate_charger_actual_current` remained 0 A and both charger-power
   sensors remained 0 kW. The test was therefore not escalated to 10 A or 15 A.
6. The 11:55 Brain4 tick reduced `number.fox_force_charge_power` from 9.9 to
   8.5 kW after observing grid draw above the policy cap. At the next observation,
   the physical battery signal was still near -10.9 kW and grid import was
   12.052 kW, showing that command/readback response is not instantaneous.

The result is **inconclusive for concurrent maximum charging**: the battery side
was exercised, but the EV never drew physical current. It does confirm that the
10 kW Brain4 cap is a periodic/reactive policy mechanism, not an instantaneous
site clamp, and that control design must allow for both Tesla start latency and
Fox power-command latency.

## Restoration and final verification

The following values were restored in a controlled order:

- EV charge request stopped; switch `off`
- `number.eva_charge_current` returned to 15 A
- `input_select.brain4_manual_override` returned to `Auto`
- `input_boolean.ev_smart_charging_enabled` returned to `on`

Final live verification at approximately 11:57 AEST:

- Brain4 effective desired mode `Self Use`; Fox work mode `Self Use`
- EV smart charging `on`; effective current 0 A; measured current/power 0
- manual override `Auto`; EV setting 15 A; charge switch `off`
- grid import 0.028 kW, PV 3.053 kW, native load 3.954 kW
- battery SoC 57% (54% before the force-charge test)

No config, automation, shadow, limit or documentation reference was changed.
The safest next test is a Recorder-backed observation of a naturally permitted EV
start during a cheap window, sampling grid import, native load/PV, actual EV amps
and physical battery power at sub-five-minute intervals.
