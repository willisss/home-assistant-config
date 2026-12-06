# Session Log - Hot Water Shelly Temp Recovery Automation

- Timestamp: 2026-07-02 12:49:36 AEST
- Scope: Add a purpose-built recovery automation so a hot-water Shelly temperature sensor dropout first attempts a Shelly restart before notifying Rich on iPhone
- Outcome: PASS

## Summary

The hot-water Shelly family was identified as:

- temperature sensor: `sensor.garage_hotwatersystem_device_temperature`
- mains switch: `switch.garage_hotwatersystem`
- restart button sibling: `button.shellyplus1pm_a0dd6c2a5b94_restart`

I did not find a dedicated existing YAML automation specifically tied to that temperature sensor notification, so the cleanest safe change was to add a small dedicated recovery automation rather than risk altering an unrelated generic alert flow.

## Change Deployed

Added new automation:

- `automation.hot_water_restart_shelly_when_temp_sensor_drops_out`

Alias:

- `Hot Water - restart Shelly when temp sensor drops out`

Behavior:

1. Trigger when `sensor.garage_hotwatersystem_device_temperature` is:
   - `unknown` for 5 minutes, or
   - `unavailable` for 5 minutes
2. Press the Shelly restart button:
   - `button.shellyplus1pm_a0dd6c2a5b94_restart`
3. Wait up to 2 minutes for the temperature sensor to change
4. If the temperature sensor is still invalid after the recovery wait, send an iPhone notification

## Why This Shape

This keeps the recovery loop tight and avoids spamming notifications for short-lived dropouts.

It also avoids interfering with the hot-water control automations that manage the mains window and heating-detected logic.

## Files Touched

### Local

- `live_automations.yaml` (mirror/reference updated)
- `/private/tmp/automations_live_20260702_hotwater.yaml` (temporary working copy)
- `docs/session_logs/_mirror_from_ha/20260702_124936_aest__session_log__hot_water_shelly_temp_recovery_automation.md`

### Remote

- `/config/automations.yaml` (modified)
- `/config/automations.yaml.pre_hotwater_shelly_temp_recovery_20260702_0911` (backup)
- `/config/docs/session_logs/20260702_124936_aest__session_log__hot_water_shelly_temp_recovery_automation.md`

## Validation

1. Identified the hot-water Shelly entity family on the HA host.
2. Confirmed the restart button sibling from the same device via the entity registry.
3. Patched the live automations file via a local working copy.
4. Ran HA config validation:
   - `sudo docker exec homeassistant python -m homeassistant --script check_config -c /config`
   - result: passed
5. Reloaded automations via `automation.reload`
6. Verified the new automation entity exists and is enabled:
   - `automation.hot_water_restart_shelly_when_temp_sensor_drops_out = on`

## Notes

- This automation only notifies after a failed automatic restart attempt.
- It does not currently send a “recovered successfully” message, which keeps the signal quieter.
