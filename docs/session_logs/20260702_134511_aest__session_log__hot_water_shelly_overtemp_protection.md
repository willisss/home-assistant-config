# Session Log - Hot Water Shelly Overtemp Protection

- Timestamp: 2026-07-02 13:45:11 AEST
- Scope: Add a dedicated over-temperature protection automation for the hot-water Shelly so sustained high device temperature turns off the hot-water mains switch and alerts Rich on iPhone
- Outcome: PASS

## Summary

The hot-water Shelly already had a recovery automation for sensor dropout / unavailable state.

This change deliberately separates that failure mode from genuine heat:

- dropout / unavailable sensor -> Shelly restart attempt, then notify if still offline
- sustained high device temperature -> turn off the hot-water mains switch and send a time-sensitive iPhone notification

## Change Planned

New automation:

- `hot_water_shelly_overtemp_shutdown`
- alias: `Hot Water - shut down Shelly on sustained high temperature`

Behavior:

1. Trigger when `sensor.garage_hotwatersystem_device_temperature` stays above `70` C for `5` minutes.
2. Turn off `switch.garage_hotwatersystem`.
3. Send a time-sensitive notification to `notify.mobile_app_iphone17pro`.

## Files Updated

- `/Users/rich/Documents/New project/live_automations.yaml`
- `/Users/rich/Documents/New project/solar-brain-analysis-package-2026-05-19/config/automations.yaml`
- `/config/automations.yaml` (after deployment)

## Validation Plan

- Back up `/config/automations.yaml`
- Deploy updated file to HA
- Run `check_config`
- Reload automations
- Confirm the new automation entity exists and is enabled

## Validation Results

- Backup created: `/config/automations.yaml.pre_hotwater_overtemp_20260702_1348`
- Updated automations deployed to `/config/automations.yaml`
- `check_config` passed
- Automations reloaded successfully
- Verified live entity:
  - `automation.hot_water_shut_down_shelly_on_sustained_high_temperature`
  - state: `on`
  - id: `hot_water_shelly_overtemp_shutdown`

## Notes

- The threshold and hold time are intentionally conservative: `70 C` for `5` minutes.
- This automation does not reboot the Shelly on high temperature; it cuts load and alerts instead.
