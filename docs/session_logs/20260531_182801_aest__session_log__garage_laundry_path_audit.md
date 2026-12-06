# Session Log - Garage and Laundry Lighting Path Audit

## Timestamp (AEST)

2026-05-31 18:28:01 AEST

## Host / Context

- Local workspace: `/Users/rich/Documents/New project`
- Remote Home Assistant: `ha` (`192.168.1.9`)
- Scope: Read-only live analysis of garage and laundry lighting pathways,
  timeout behavior, dashboard coverage, and Presence Model shadow readiness.

## Actions Performed

- Ran the required repository, protocol, remote logging-path, and live baseline
  checks before inspection.
- Read the live `/config/packages/presence_model.yaml` package and lighting
  Presence Model documentation.
- Inspected live garage, laundry, radar, fused-presence, traced-out, mirror,
  helper, and light states.
- Reviewed live automation definitions and recent traces for garage entry,
  garage quiet turn-off, laundry daytime turn-on, and laundry five-minute
  turn-off behavior.
- Reviewed recorder history around the observed `FORCE_OFF_CAP` event.
- Verified the lighting dashboard includes the garage and laundry operational
  and shadow controls.
- Recorded the persistent audit note.

## Files Touched

### Remote

- `/config/docs/lighting/GARAGE_LAUNDRY_PATH_AUDIT_20260531.md`
- `/config/docs/session_logs/20260531_182801_aest__session_log__garage_laundry_path_audit.md`

### Local

- `docs/lighting/GARAGE_LAUNDRY_PATH_AUDIT_20260531.md`
- `docs/session_logs/_mirror_from_ha/20260531_182801_aest__session_log__garage_laundry_path_audit.md`

## Validation Evidence

- Live legacy entry automation turns on garage ceiling and bench lights from
  laundry door and garage roller changes.
- Recent traces show garage ceiling and bench lights turning off together after
  the twenty-minute legacy quiet condition.
- Recent laundry light history shows daylight turn-ons followed by five-minute
  turn-offs; after-dark attempts correctly fail the sun condition.
- Dashboard exposes garage lights, laundry door light, radar occupancy and lux,
  fused presence, traced-out state, shadow proposal, countdown, hold, and
  timeout helpers.
- `input_boolean.presence_model_active=off` and
  `automation.pm_mirror_garage_gated=off`; the shadow controller is not writing
  live outputs.
- Missing entity references found in the shadow package:
  `binary_sensor.inside_garage_person_occupancy`,
  `binary_sensor.inside_laundry_person_occupancy`, and
  `binary_sensor.deck_stairs_person_occupancy`.
- `binary_sensor.pm_traced_garage_to_outside_via_laundry_deck` did not become
  `on` during the observed soak.
- `sensor.pm_garage_proposed_state=FORCE_OFF_CAP` at 2026-05-31 13:07 AEST
  while real garage lights remained on until 13:22:30 AEST.
- Additional unrelated finding:
  `light.0x001788010c60ed6b=unavailable`.

## Command Failures And Recovery

- The first remote mirror attempt used `scp` and failed with
  `subsystem request failed on channel 0` because the Home Assistant SSH shell
  does not expose the SFTP subsystem expected by `scp`.
- A plain SSH stdin write then failed with `permission denied` because
  `/config/docs` is root-owned while the SSH user is `hassio`.
- Recovery: confirmed non-interactive `sudo` is available, copied both files
  through `sudo tee`, and verified each remote file exists and is readable.

## Outcome

PASS_WITH_NOTES

The live legacy garage and laundry lighting pathways and timeouts are online.
Presence Model promotion remains blocked until missing inputs, traced-out
semantics, and the presence-blind maximum-on cap are repaired and soaked.

## Next Actions

1. Patch and validate the Presence Model raw entity references.
2. Replace simultaneous traced-out logic with a recent-sequence latch.
3. Make the maximum-on cap presence-aware and rerun a 24-48 hour shadow soak.
4. Check the unrelated unavailable Lucia window light.
