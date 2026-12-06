# Laundry appliance classifier — session log

**Date:** 2026-09-24 AEST
**Scope:** observer-only appliance classification from `sensor.power_gpo_laundry`.

## Evidence and design

- The laundry GPO serves only the washing machine and dryer.
- A user-confirmed 30 C everyday wash on 2026-09-24 showed brief ~2 kW heater
  bursts, followed by choppy ~100--800 W motor/pump activity.
- Two-week Recorder review showed sustained/repeating >=1.5 kW periods for
  likely dryer runs, and a 3.874 kW peak consistent with simultaneous heating.

## Change

Added four top-level template entities in `config/templates.yaml`:

- `binary_sensor.laundry_dryer_running`: >=1.5 kW for 8 min, held 10 min.
- `binary_sensor.laundry_washer_activity`: 100--1000 W for 2 min, held 10 min.
- `binary_sensor.laundry_both_heating`: >=3 kW for 30 sec, held 2 min.
- `sensor.laundry_appliance_state`: conservative `Idle` / `Washing machine` /
  `Dryer` / `Both heating` observer state, including its detection contract.

The classifier deliberately does **not** read or write the existing
UI-managed `sensor.ev_laundry_circuit_status`; therefore it cannot alter EV
interlocking or any actuator.

## Validation and activation

- Parsed YAML locally with PyYAML.
- Home Assistant `check_config` initially rejected list-form `template:` inside
  a package; definitions were moved to the existing top-level template include.
- Re-ran `python3 -m homeassistant --script check_config -c /config`: exit 0.
- Reloaded only `template.reload`.
- Confirmed all four entities exist. `sensor.laundry_appliance_state` reported
  `Idle` at 27.8 W. The three binary sensors begin as `unknown` while their
  configured `delay_off` periods elapse after the integration reload; this is
  expected and they do not feed any control path.

## Next calibration

Obtain a user-labelled dryer cycle and review the state history before adding
completion notifications. A single combined GPO cannot identify a quiet washer
while a dryer is active except during the >=3 kW simultaneous-heating signal.

## Confidence observer follow-up

Added `sensor.laundry_classification_confidence`, also observer-only. Its state
is a percentage for the current candidate and its attributes expose the
candidate, per-device scores, instantaneous power, and rationale. Confirmed
states score `Dryer` at 90%, `Washing machine` at 70%, and `Both heating` at
100%; pending signals are deliberately lower. No automation consumes it.

## Overview dashboard placement

The user-facing Overview uses Home Assistant's automatic `original-states`
strategy rather than manually authored cards. Replacing that strategy to add a
card would discard the generated layout, so the five classifier entities were
assigned through the supported entity-registry API to the existing `Laundry`
area instead. They now appear in the Laundry grouping on Overview; no dashboard
configuration or ADO surface was changed.
