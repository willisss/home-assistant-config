# Session log — repository runtime hygiene

**Date:** 2026-07-23 21:10 AEST
**Scope:** Close out unrelated live-mirror churn after the unified shadow
scorecard deployment. Repository/documentation only; no Home Assistant runtime
configuration or entity state changed.

## Baseline

- Starting commit: `b5375bb` (`Expand shadow scorecard with ranked and EV recovery`).
- The ordinary worktree contained:
  - one tracked modification to
    `config/zigbee2mqtt/coordinator_backup.json`;
  - live pre-change backup files (`*.bak*`);
  - two documentation backup archives (`*.tgz`); and
  - the 2026-07-22 and 2026-07-23 Brain4 per-decision CSVs.
- The coordinator diff was normal Zigbee2MQTT-generated state churn: backup
  timestamp and network frame counter only.
- The generated files were retained. Nothing was deleted from the HA host or
  local live-config mirror.

## Change

1. Added repository-level ignore rules for:
   - `config/**/*.bak*`
   - `config/**/*.tgz`
   - `config/brain4_logs/*.csv`
   - `config/brain4_ranked_state.json*`
   - `config/zigbee2mqtt/coordinator_backup.json`
2. Removed `config/zigbee2mqtt/coordinator_backup.json` from the Git index with
   `git rm --cached`; the physical file remains present locally and on HA.
3. Added the policy to `docs/brain_v4/OPERATING_RUNBOOK.md` and its mirrored
   live copy.
4. Left previously committed historical backups and Brain4 CSVs unchanged.
5. Deliberately did not add these paths to `.ha-sync-excludes`: the local
   config tree remains a faithful recovery mirror while Git ignores generated
   churn.
6. Moved the ranked state/lock ignore to the repository-level `.gitignore`.
   The live `/config/.gitignore` does not contain that local policy, so keeping
   it in tracked `config/.gitignore` caused every live sync to remove the rule
   and expose `brain4_ranked_state.json.lock`.

## Backups

- Local repository ignore file:
  `/private/tmp/HomeAssistant.gitignore.pre_runtime_hygiene_20260723_2115`
- Live runbook:
  `/config/docs/brain_v4/OPERATING_RUNBOOK.md.bak_pre_repo_hygiene_20260723_2110`

## Verification

- `git ls-files --others --exclude-standard` returned no ordinary untracked
  files before this session log was added.
- Ignored artifact inventory after the rule change:
  - 111 backup files;
  - 2 documentation archives;
  - 2 newly generated runtime CSVs; and
  - 1 ranked-engine state/lock file;
  - 1 coordinator backup.
- Local coordinator backup remained present and non-empty.
- Live and local coordinator SHA-256 matched:
  `718de7af1f69cdbe09d4db5172c301225430375469e38e3a2cc61697652e72b4`.
- Canonical and mirrored runbook copies matched before deployment.
- Live runbook SHA-256 after deployment:
  `3f558c09bce2c0ebbd6b7bbd015031e6190f5ed0ed753bef2e11c804a1f799ba`.
- The final live sync returned its established exit `23` only for the protected
  unreadable files listed by the sync process; copied content completed.
- `git diff --check` passed.

## HA safety disposition

- No `.storage` edit.
- No package, automation, script, helper, entity ID, or actuator changed.
- No configuration validation or domain reload was required because this was
  repository/documentation hygiene only.
- Brain4, `select.fox_work_mode`, EV control, and every shadow remained
  untouched.

## Rollback

To resume versioning generated coordinator state, remove its `.gitignore` rule
and force-add the retained file. Remove the other ignore rules only if live
backup/runtime artifacts are intentionally to become source-controlled again.
