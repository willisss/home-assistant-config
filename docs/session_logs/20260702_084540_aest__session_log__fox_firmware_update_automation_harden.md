# Session Log - Fox Firmware Update Automation Harden

- Timestamp: 2026-07-02 08:45:40 AEST
- Scope: Diagnose why the FoxESS firmware notification automation appeared to fire inconsistently and deploy a narrowly scoped hardening fix
- Outcome: PASS

## Summary

The automation itself was simple and healthy, but the triggering entities were not behaving like true firmware-update signals.

Recent live HA history showed that:

- `sensor.fox_manager_version`
- `sensor.fox_master_version`
- `sensor.fox_slave_version`

were flapping through:

- valid version -> `unknown` -> same valid version

around Home Assistant / integration restarts and reconnects.

The existing automation treated those reconnection transitions exactly like a real firmware-version change.

## Diagnosis

### Live automation before fix

Automation:

- `automation.foxess_firmware_update_detected`

Behavior before fix:

- trigger on **any** state change of the three firmware-version sensors
- delay 15 seconds
- notify iPhone

### Why it felt inconsistent

Recent history on the HA host showed this pattern repeatedly:

- `1.58 -> unknown -> 1.58`
- `1.70 -> unknown -> 1.70`
- `1.03 -> unknown -> 1.03`

That means:

1. restarts / reconnects could produce a notification even though no firmware changed
2. multiple clustered state changes were debounced into one message, which made behavior feel irregular rather than clearly broken

## Change Deployed

Modified only the FoxESS firmware notification automation in:

- `/config/automations.yaml`

Added a guard after the debounce delay:

- ignore transitions where `from_state` is invalid
- ignore transitions where `to_state` is invalid
- only notify when both states are valid and different

### Practical effect

The automation now ignores:

- `unknown -> same version`
- `unavailable -> same version`
- other reconnect churn

and only notifies on a real valid-version change like:

- `1.58 -> 1.59`

## Files Touched

### Local

- `live_automations.yaml` (mirror/reference updated)
- `/private/tmp/automations_live_20260702.yaml` (temporary working copy)
- `docs/session_logs/_mirror_from_ha/20260702_084540_aest__session_log__fox_firmware_update_automation_harden.md`

### Remote

- `/config/automations.yaml` (modified)
- `/config/automations.yaml.pre_fox_fw_update_harden_20260702_1204` (backup)
- `/config/docs/session_logs/20260702_084540_aest__session_log__fox_firmware_update_automation_harden.md`

## Validation

1. Confirmed live automation definition on HA host.
2. Pulled recent HA history for:
   - `automation.foxess_firmware_update_detected`
   - `sensor.fox_manager_version`
   - `sensor.fox_master_version`
   - `sensor.fox_slave_version`
3. Verified repeated `unknown -> same version` churn.
4. Patched the live automation file via a local working copy.
5. Ran HA config validation:
   - `sudo docker exec homeassistant python -m homeassistant --script check_config -c /config`
   - result: passed
6. Reloaded automations via HA service call:
   - `automation.reload`
7. Verified the automation entity came back healthy and enabled.

## Notes

This fix intentionally does **not** attempt to detect a hypothetical firmware update sequence of:

- old version -> `unknown` -> new version

because the main observed problem was false positives from reconnect churn. If FoxESS firmware updates later prove to transition through `unknown`, the next step would be to add helper-backed last-known-version tracking rather than a simple state-transition guard.
