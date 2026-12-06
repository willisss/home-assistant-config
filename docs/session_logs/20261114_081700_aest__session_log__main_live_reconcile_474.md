# Session log: main to live reconcile (Work Item #474)

- **Timestamp:** 2026-11-14 08:17 AEST
- **AI-WRITE-SYNC:** garnet-lantern-quill-3917 (previous observed: thistle-beacon-harrow-2864)
- **Work Item:** Task #474 (parent Feature #324, controlled release and deployment)
- **Host/context:** Claude Code on the workstation; live access via `ssh ha` and the Supervisor Core API
- **Branch:** `work-item/474-main-live-reconcile` (from `azure/main` 05b7306)

## Scope

Rich asked to "get main to live". A read-only preflight compared live `/config`
against `azure/main`, `origin/main`, local `main` and the working tree, by
sha256, for deployable config only. Rich approved deploying only the two
repo-ahead Brain4 packages and removing the test blind script from the repo.

## Drift findings (pre-deploy)

- **Live-newer (not deployed; reconcile into the repo separately):** `automations.yaml`
  (Alarmo critical-person/night-camera work, written 2026-11-14 08:05),
  `configuration.yaml`, `scripts.yaml` (`color_temp_kelvin`, HTTPS media URL),
  `packages/presence_model.yaml`, `packages/brain4_load_shadow.yaml`,
  `packages/alarmo_presence_confidence.yaml` (the repo's `amy_iphone_17` is wrong;
  live `amy_iphone` is correct), `templates.yaml` (laundry classifier),
  `packages/web_access_cert_renewal.yaml`, `packages/presence_icloud3_health.yaml`.
- **Repo-ahead (deployed):** `packages/brain4_apply.yaml` was missing commit 93daef0
  (separate cooldown and safety observability), which the live write of
  2026-09-11 07:26 regressed. `packages/brain4_shadow_scorecard.yaml` was
  missing the promoted-load and garage-ceiling-light attributes.
- **Removed:** `test_bedroom_master_blind_gradual_open` from `config/scripts.yaml`
  (repo only; it was never on live).

## Actions

1. Backed up the live files to `/config/packages/brain4_apply.yaml.bak_pre_474_20261114_081435`
   and `/config/packages/brain4_shadow_scorecard.yaml.bak_pre_474_20261114_081435`.
2. Wrote the `azure/main` versions to live. sha256 values matched:
   brain4_apply `e74b2f5f…7b71`, scorecard `c8c00b02…fc9`.
3. `check_config` returned `valid`, with no errors or warnings.
4. Reloads: `automation.reload` 200, `command_line.reload` 200,
   `homeassistant.reload_core_config` 200. `counter.reload` returned 400 because
   the counter integration has no reload service in this Core version. Core was
   not restarted.
5. Removed the test blind script from the repo. No physical device was operated.

## Validation

- `sensor.brain4_shadow_scorecard` updated at 22:15:22Z and now exposes
  `promoted_load_mae_kwh` = 1.271 and `garage_ceiling_light_total_kwh` = 4.234. The
  state remains `degraded`, as it was before deployment.
- `automation.brain4_apply_foxess_mode` ran at 22:15:00Z on the reloaded config,
  with no brain4/command_line entries in the error log.
- `counter.brain4_apply_safety_block_count` = 2147 (no longer incremented by
  cooldown blocks).
- `counter.brain4_apply_cooldown_block_count` stays `unavailable` until the next
  Core restart. Until then the cooldown branch's increment targets a missing
  entity and still reaches its `stop`, so the actuator behaviour is unchanged.

## Rollback

```
sudo cp -p /config/packages/brain4_apply.yaml.bak_pre_474_20261114_081435 /config/packages/brain4_apply.yaml
sudo cp -p /config/packages/brain4_shadow_scorecard.yaml.bak_pre_474_20261114_081435 /config/packages/brain4_shadow_scorecard.yaml
```
Then run `check_config`, `automation.reload` and `command_line.reload`.

## Files touched

- Live: `/config/packages/brain4_apply.yaml`, `/config/packages/brain4_shadow_scorecard.yaml`,
  the two `.bak_pre_474_*` backups, and this log.
- Repo: `config/scripts.yaml`, plus this log.

## Outcome

PASS_WITH_NOTES. The cooldown counter activates at the next planned Core restart.

## Next actions

- Activate `counter.brain4_apply_cooldown_block_count` at the next planned Core restart.
- Reconcile the live-newer files listed above into the repo through a PR.
- `origin/main` (GitHub) and `azure/main` have diverged; choose one canonical main.
