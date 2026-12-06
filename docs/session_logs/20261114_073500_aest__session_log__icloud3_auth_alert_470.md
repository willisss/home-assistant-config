# Session log — iCloud3 authentication alert (User Story 470)

- **Timestamp:** 2026-11-14 07:35 AEST
- **AI-WRITE-SYNC:** fennel-ridge-lattice-7419 (previous observed: quill-tundra-meridian-5208)
- **Work Item:** Azure Boards User Story #470 (parent Feature #325)
- **Host/context:** Claude Code on Rich's Mac; isolated worktree branched from `azure/main`; live read via `ssh ha` and the Supervisor API (read-only)
- **Lane:** production change candidate (notification only). Not deployed.

## Trigger

While verifying Task 416, `device_tracker.amy_iphone_17` showed `home` while Amy was out. Root cause: iCloud3 v3.7.7 (`custom_components/icloud3`) raised "Apple Authentication needed" at 06:44 AEST after a Core restart and fell back to stale Companion-app data (`location_source=MobApp`). Rich re-authenticated; `sensor.icloud3_alerts` returned to `none` at 07:15 AEST. Rich asked to be told when this happens.

## Change

New `config/packages/presence_icloud3_health.yaml`:

- `binary_sensor.icloud3_authentication_needed` (problem; 1-minute `delay_on`) matches `sensor.icloud3_alerts` against `authenticat|verification code|two-factor|2fa`.
- Automation `icloud3_authentication_needed_alert`: a time-sensitive push to `notify.mobile_app_iphone17pro` and a persistent notification when the sensor turns on (including a restored `on` at start-up); a reminder on 6-hour boundaries only after 6 hours continuously on; on clear it dismisses both.
- Messages never echo the alert text, because it contains the Apple account identifier.

Owner: Rich. Affected entities: the new binary sensor and automation only. No actuator, Alarmo, or device action.

## Validation

- Ruby YAML parse with anchors resolved: 3 choose branches with the expected actions.
- Live template engine (HA 2026.11.0): the match expression returns True for the real alert text and a verification-code message, and False for `none`, an unrelated alert, and the current live value.
- `check_config` not yet run; it runs in the deployment preflight.

## Rollback

Delete `/config/packages/presence_icloud3_health.yaml`; reload automations and template entities.

## Outcome

PASS_WITH_NOTES. Candidate committed on `work-item/470-icloud3-auth-alert`; deployment awaits Rich's explicit approval.
