# Session log — replace retired Amy notifier in Frigate and Grid automations (Task 475)

- **Timestamp:** 2026-11-14 09:00 AEST
- **AI-WRITE-SYNC:** basalt-heron-quiver-5530 (previous observed: lichen-orchard-spindle-4097)
- **Work Item:** Azure Boards Task #475 (parent User Story #349)
- **Host/context:** Claude Code on Rich's Mac; branch `work-item/475-amy-notifier-cleanup` stacked on PR 41
- **Lane:** production change candidate. Owner: Rich.

## Change

`notify.amys_iphone_17` → `notify.mobile_app_amyiphone` (verified under Task 416) in:

- `1769341941077` Frigate - Critical Alert (zones)
- `1770596011529` Grid is unavailable

Service name only. Triggers, conditions, the Grid automation's two switch `turn_off` actions and Rich's notifications are unchanged. In both automations Amy's action is last, so the retired service only logged an error.

## Validation

- Live `automations.yaml` was byte-identical to the Task 416 deployment (no drift).
- The script `swap_amy_notifier.py` asserts exactly one occurrence per automation and none elsewhere afterwards.
- Per-automation comparison, live vs candidate: only these two automations differ; the text diff is two lines.
- No `notify.amys_iphone_17` references remain in `automations.yaml`.

## Outcome

PASS_WITH_NOTES. Deployment awaits Rich's explicit approval.

## Deployment (2026-11-14 ~09:05 AEST, Rich's explicit approval)

- Preflight: live unchanged since the candidate was built. Backup `/config/automations.yaml.ai_20261114_475`.
- `check_config` valid; reloaded `automation` only.
- Loaded config: `1769341941077` → `[iphone17pro, amyiphone]`; `1770596011529` → `[turn_off, turn_off, iphone17pro, amyiphone]`. Both `on`. Unavailable automations unchanged at 4.
- Rollback: restore the backup; reload `automation`.

Final outcome: PASS.
