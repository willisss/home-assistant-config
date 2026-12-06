# Session log — garage lighting operator instructions

**Timestamp (AEST):** 2026-09-17 18:55:13 AEST
**AI-WRITE-SYNC:** `lantern-garage-sentinel-6418`

## Host and scope

- Workspace: `/Users/rich/HomeAssistant`
- Live Home Assistant context: `/config` read-only inspection
- Lane: documentation following a read-only safety diagnosis
- Work Item: not supplied for this user-requested operator document; no
  automation or device change was made.

## Actions performed

1. Inspected the reviewable and live garage presence-model configuration,
   current Home Assistant entity states, and state history without issuing any
   device-control or configuration-write service call.
2. Documented the immediate manual/hold response, normal operating behaviour,
   status indicators, the single-writer boundary, and the current unsafe
   hard-cap/radar condition.
3. Kept all pre-existing workspace changes untouched.

## Files touched

- Local: `docs/garage-lighting-instructions.md`
- Local: this session log
- Live: no configuration or device state changed during diagnosis. This session
  log will be mirrored to `/config/docs/session_logs/` after commit.

## Validation evidence

- Live state at inspection: `input_boolean.presence_model_active=on`,
  `input_boolean.garage_lights_cap_lockout=on`,
  `sensor.pm_garage_proposed_state=FORCE_OFF_CAP`, and each of the three garage
  lighting circuits was `off`.
- `binary_sensor.garage_presence_radar_2_occupancy` had remained `on` since
  2026-09-17 05:59 AEST; the hard-cap lockout was set at 06:00 AEST.
- Live and workspace presence-model package hashes differ, so no configuration
  was copied between them.
- Markdown reviewed for accurate entity names and safety instructions.

## Outcome

**PASS_WITH_NOTES.** Operator guidance is recorded. The live lighting fault is
diagnosed but not repaired, and no physical light was operated.

## Next actions

1. Repair the stale/false radar signal and hard-cap recovery logic in a scoped
   production change linked to an Azure Boards Work Item.
2. Validate the repair using a real entry, a normal quiet timeout, a held visit,
   and a cap-expiry test before removing the current safety warning.
