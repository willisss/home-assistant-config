# Session log — restore Amy to Alarmo alarm notifications (Task 416)

- **Timestamp:** 2026-11-14 08:45 AEST
- **AI-WRITE-SYNC:** lichen-orchard-spindle-4097 (previous observed: thistle-beacon-harrow-2864)
- **Work Item:** Azure Boards Task #416 (parent User Story #414)
- **Host/context:** Claude Code on Rich's Mac; branch `work-item/416-amy-alarm-notify` from the PR 37 branch
- **Lane:** production change candidate. Owner: Rich.

## Evidence

- Amy's Companion app was re-established by Rich on Amy's phone. Its notify service is `notify.mobile_app_amyiphone`; `notify.mobile_app_iphone` no longer exists.
- Plain test (tag `ha_test_416`): Rich confirmed it was received.
- Critical test (tag `ha_critical_test_416`, `critical: 1`, volume 0.3), sent with Rich's agreement: Rich confirmed it was heard.
- iCloud3 now links `device_tracker.amy_iphone` to the Companion tracker `device_tracker.amys_iphone_17` (set by Rich in the iCloud3 UI).

## Change

- `config/automations.yaml` `1768825310921` (Night sustained critical person): adds a `notify.mobile_app_amyiphone` critical notification identical to Rich's.
- `config/packages/alarmo_trigger_notification.yaml`: adds Amy's identical critical notification; header lists both recipients.
- `docs/alarmo-behaviour.md`: both recipients documented; the retired service must not be reintroduced.

Applied by the idempotent script `add_amy_notify.py` (session scratchpad). The script duplicates Rich's block with only the service changed.

## Live deployment candidate (not yet deployed)

- Live `automations.yaml` was byte-identical to the Task 473 deployment. The candidate differs only in automation `1768825310921` (per-automation comparison).
- The live `alarmo_trigger_notification.yaml` was still the azure/main version calling the absent `notify.amys_iphone_17` (PR 37 was never deployed). The candidate replaces that action with `notify.mobile_app_amyiphone` and updates the header; nothing else differs.
- Ruby YAML parse passes; both paths now notify `[iphone17pro, amyiphone]`.

## Out of scope

`notify.amys_iphone_17` remains in `1769341941077` (Frigate - Critical Alert) and `1770596011529` (Grid is unavailable).

## Outcome

PASS_WITH_NOTES. Deployment awaits Rich's explicit approval.

## Deployment (2026-11-14 ~08:50 AEST, Rich's explicit approval)

- Preflight: both live files unchanged since the candidate was built.
- Backups: `/config/automations.yaml.ai_20261114_416` and `/config/alarmo_trigger_notification.yaml.ai_20261114_416` (outside `packages/`, so it is not loaded).
- `check_config` valid; reloaded `automation` only.
- Verified: loaded `1768825310921` actions end with `notify.mobile_app_iphone17pro`, `notify.mobile_app_amyiphone`. Night trigger, trigger-source notification, de-escalation and marker-clear automations `on`. Alarmo `armed_home`; marker `off`. No related errors in the HA log; unavailable automations unchanged at 4 pre-existing orphans.
- Rollback: restore both backups; reload `automation`.

Final outcome: PASS.
