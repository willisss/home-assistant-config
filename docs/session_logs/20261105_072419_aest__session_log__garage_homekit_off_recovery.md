# Session log — garage HomeKit off recovery

**Timestamp (AEST):** 2026-11-05 07:24:19 AEST
**AI-WRITE-SYNC:** `ember-garage-beacon-6147`
**Work Item:** Azure Boards Task #456, under User Story #359

## Host and scope

- Workspace: `/Users/rich/HomeAssistant`
- Live target: `/config/packages/presence_model.yaml`
- Lane: scoped production repair after read-only incident diagnosis
- Owner/writer: `automation.pm_mirror_garage_gated`
- Affected actuators: `switch.garage_ceilinglight`,
  `switch.garage_benchlight`, and `switch.light_garage_bikes`

## Actions performed

1. Correlated Recorder and Logbook history for 4 November 2026. At 19:29:11
   and 19:29:51 AEST, HomeKit issued explicit garage-light `turn_off`
   commands while `sensor.pm_garage_proposed_state` remained
   `ON_QUIET_WINDOW`. The PM writer did not initiate those shutoffs.
2. Inspected Apple Home. Its only configured automation was `Sunrise, Daily`,
   controlling three blinds; there was no garage-light Apple Home automation.
3. Reconciled the live-only entry-prime, night-gate, cap-cooldown, trusted
   re-entry, and current second-camera logic into the already modified local
   package without overwriting unrelated worktree files.
4. Added a narrow trigger to the existing sole garage writer. When a garage
   circuit remains off for three seconds, all three circuits are off, the PM
   proposal still says `ON`/`ON_QUIET_WINDOW`, and fused presence cleared less
   than 120 seconds ago, the existing PM writer restores all three circuits.
   Normal PM shutoffs, the night entry gate, cap lockout, and stale visits do
   not satisfy this recovery path.
5. Copied the previous live package to `/tmp/presence_model.pre456.yaml`,
   installed the reviewed candidate, passed full Home Assistant configuration
   validation, and reloaded only the automation domain.

## Files touched

- Local and live: `config/packages/presence_model.yaml`
- Local and live: this session log
- Temporary rollback copy: `/tmp/presence_model.pre456.yaml`

No other pre-existing modified or untracked repository file was staged or
changed by this work.

## Validation evidence

- Preflight live hash matched the reconciled snapshot:
  `b3d2eae70fd21ed4b7dc3181511e404ced2703e05ac1c4b3eadbe79c4f238c51`.
- PyYAML structural parse: PASS.
- Home Assistant native YAML loader: PASS.
- `python3 -m homeassistant --script check_config -c /config`: PASS.
- Deployed local/live package SHA-256:
  `880a077b27c136852f98265d84c44b8206fa5cdc733e66ef3a32bc5a7ad3178c`.
- `automation.pm_mirror_garage_gated` and
  `automation.pm_garage_enforce_hard_cap` were both `on` after reload.
- Core logs contained no matching invalid-config or garage-package error.
- No light, radar-setting, garage-door, or other physical-device service was
  called during diagnosis, deployment, or verification.
- The initial SCP validation attempt failed because the SSH add-on does not
  provide an SCP subsystem. The established `ssh ... tee`/stdin approach was
  used instead. A subsequent `docker cp` temporary-path attempt did not expose
  the file inside Core; streaming the candidate to a Core-side temporary file
  produced the successful native-loader result.

## Outcome

**PASS_WITH_NOTES.** The live controller now recovers the observed HomeKit
all-off failure pattern only during a recent active visit. A natural or
controlled HomeKit recurrence is still required to confirm the complete
three-second recovery path without deliberately operating lights in this
session.

## Rollback

Restore `/tmp/presence_model.pre456.yaml` to
`/config/packages/presence_model.yaml`, run the full configuration check, and
reload only automations. The rollback removes the external-off recovery while
restoring the exact pre-change live package.

## Next actions

1. Observe the next HomeKit all-off event during a detected garage visit and
   confirm all three circuits recover after three seconds.
2. If an intentional manual all-off is restored unexpectedly, add an explicit
   manual-session/release helper rather than weakening presence safety.
3. Continue the Garage Lighting V2 source-attribution soak under User Story
   #359; do not introduce a second automatic writer.
