# Session log — Alarmo absent-notifier candidate (Task 415)

- **Timestamp:** 2026-11-14 07:11:22 AEST
- **AI-WRITE-SYNC:** quill-tundra-meridian-5208 (previous observed: slate-willow-compass-4471 in the session-log chain; HEAD commit trailer on `work-item/469-live-reconcile` was cobalt-heron-lantern-3916)
- **Work Item:** Azure Boards Task #415 (parent User Story #414); Amy recipient deferred to Task #416
- **Host/context:** Claude Code on Rich's Mac; isolated worktree branched from `azure/main`; live read via `ssh ha` and the Supervisor API (read-only)
- **Lane:** production change candidate, source review only. No deployment, reload, alarm operation, or physical test.

## Live baseline (read-only)

| Item | Finding |
|---|---|
| Live `automations.yaml`, `configuration.yaml` | Identical to GitHub `work-item/469-live-reconcile` HEAD; no Night-camera marker logic |
| Live `alarmo_presence_confidence.yaml`, `alarmo_trigger_notification.yaml` | Running; byte-identical to `azure/main` |
| `input_boolean.alarmo_night_camera_trigger` | `unavailable` on live, so the trigger-source notification condition always fails (`last_triggered=None`) |
| Presence writer | Legacy `1778460691291` off; confidence layer is the sole writer |
| Live notify services | `mobile_app_iphone`, `mobile_app_iphone17pro`, `mobile_app_richiphone17`; `amys_iphone_17` absent |
| Real alarm | Night camera trigger 2026-10-08 04:37 AEST, auto-de-escalated by the legacy rule after about 23 seconds; no source notification |

## Change

- `config/automations.yaml`: removed the `notify.amys_iphone_17` action from `1768825310921` (Night sustained critical person).
- `config/packages/alarmo_trigger_notification.yaml`: removed the `notify.amys_iphone_17` action; header notes Task 416.
- `docs/alarmo-behaviour.md`: notifications documented as Rich-only until Task 416 restores Amy.

Out of scope and unchanged: `notify.amys_iphone_17` in `1769341941077` (Frigate - Critical Alert) and `1770596011529` (Grid is unavailable).

## Validation

- Ruby `YAML.safe_load` parses both YAML files; 86 automations, no duplicate ids.
- `1768825310921` actions: marker on, bedroom light, `alarm_trigger`, `notify.mobile_app_iphone17pro`.
- Package actions: `notify.mobile_app_iphone17pro` only.
- Home Assistant `check_config` was not run against this candidate; required in deployment preflight.

## Deployment blockers (not resolved here)

- `azure/main` `automations.yaml` lags live (kitchen outdoor-light hold, Halloween front-porch automation). Deploying it unmodified would regress live.
- `azure/main` `configuration.yaml` lacks the live `http:` block (Task 417). Deploying it unmodified would break HTTPS.
- Orphan registry entry `automation.alarmo_clear_night_camera_trigger_marker` will rebind when the candidate is deployed.

## Amy evidence for Task 416 (read-only)

- `notify.mobile_app_iphone` belongs to Companion-app device "iPhone", model iPhone18,3, whose sensors are named "Amy's iPhone 17". Its sensors have been `unavailable` for over 24 hours.
- `device_tracker.amy_iphone_17` (non-Companion, source of `person.amy` and the Alarmo confidence layer) reported `home` continuously for 24 hours while Rich confirmed Amy was out. The presence input is stale; it fails safe (holds Home) but would block an automatic Away.

## Outcome

PASS_WITH_NOTES. Candidate committed on `work-item/415-alarmo-notifier-candidate`; not pushed or deployed.

## Next actions

- Task 416: delivery test to `notify.mobile_app_iphone` with Rich's approval; investigate stale `device_tracker.amy_iphone_17`.
- Reconcile live-only automations into `azure/main` before any 415/419 deployment.
- Deployment preflight: live drift check, `check_config`, automation-only reload, explicit approval.
