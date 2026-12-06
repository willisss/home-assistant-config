# Session Log - Fox Firmware Update Helper Memory Deploy

- Timestamp: 2026-07-02 08:54:27 AEST
- Scope: Upgrade the FoxESS firmware update notification automation to survive `old -> unknown/unavailable -> new` update flows by adding helper-backed last-known version memory
- Outcome: PASS

## Summary

The earlier hardening step removed false positives from restart churn, but it could have missed a genuine firmware update sequence that temporarily passes through `unknown` or `unavailable`.

This deployment replaces the simple state-transition guard with persistent helper-backed version tracking.

## Change Summary

### New helpers added

In `configuration.yaml` under the existing `input_text:` section:

- `input_text.fox_last_manager_version`
- `input_text.fox_last_master_version`
- `input_text.fox_last_slave_version`

These store the last known valid firmware versions.

### Automation logic upgraded

Modified:

- `automation.foxess_firmware_update_detected`

New behavior:

1. Trigger on any state change of the three Fox version sensors
2. Wait 15 seconds for clustered churn to settle
3. Read current valid versions
4. Compare them against the stored last-known valid versions
5. If helpers are blank/unknown, seed them without notifying
6. If helpers are populated and any valid version changed, notify and then refresh the stored versions
7. Ignore invalid/temporary states during churn

This catches both:

- `1.0 -> 1.1`
- `1.0 -> unknown -> 1.1`

while still ignoring:

- `1.0 -> unknown -> 1.0`

## Files Touched

### Local

- `live_automations.yaml` (mirror/reference updated)
- `/private/tmp/configuration_live_20260702.yaml` (temporary working copy)
- `/private/tmp/automations_live_20260702_v2.yaml` (temporary working copy)
- `docs/session_logs/_mirror_from_ha/20260702_085427_aest__session_log__fox_firmware_update_helper_memory_deploy.md`

### Remote

- `/config/configuration.yaml` (modified)
- `/config/automations.yaml` (modified)
- `/config/configuration.yaml.pre_fox_fw_version_helpers_20260702_0854` (backup)
- `/config/automations.yaml.pre_fox_fw_version_helpers_20260702_0854` (backup)
- `/config/docs/session_logs/20260702_085427_aest__session_log__fox_firmware_update_helper_memory_deploy.md`

## Validation

1. Confirmed the automation problem pattern from live history:
   - version sensors repeatedly went `valid -> unknown -> same valid`
2. Added persistent helper memory using `input_text`
3. Patched the live automation to compare current valid values against stored valid values
4. Ran full HA config validation:
   - `sudo docker exec homeassistant python -m homeassistant --script check_config -c /config`
   - result: passed
5. Restarted Home Assistant to create the new helpers
6. Verified HA came back up
7. Verified the Fox version sensors returned to valid values after startup
8. Verified the automation seeded the helper values on first post-restart churn:
   - manager helper seeded to `1.58`
   - master helper seeded to `1.7`
   - slave helper seeded to `1.03`
9. Verified the automation returned to idle state after seeding

## Notes

- The initial post-restart run seeded helper memory and should not be treated as a true firmware update event.
- Future real updates should now be detected even if the Fox version sensors pass through `unknown` or `unavailable` during reboot/update churn.
