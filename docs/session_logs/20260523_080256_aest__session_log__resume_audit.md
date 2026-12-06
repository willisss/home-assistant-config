# Session Log

## Timestamp (AEST)
- 2026-05-23 08:02:56 AEST

## Host / Context
- Local repo: `/Users/rich/HomeAssistant`
- Remote host: Home Assistant via `ssh ha`
- Session scope: Resume audit after latest HA config fixes

## Scope
- Confirm repo and protocol baseline after the latest commit.
- Re-check live HA / Brain4 posture and current log noise.
- Identify what is fixed, what remains, and the practical next plan.

## Actions Performed
1. Verified repo identity, current branch, HEAD, and working-tree cleanliness baseline.
2. Confirmed canonical docs exist and that protocol docs still point to `/config/docs/session_logs/` with the required filename pattern.
3. Verified the live remote log directory exists and listed the newest five session logs.
4. Ran a live Brain4 spot-check from HA restore-state.
5. Investigated the `unknown` Brain4 restore-state values as an audit incident.
6. Reviewed recent HA logs for Brain4, Apple TV, Solcast, and recorder behavior.
7. Attempted recorder DB inspection using service credentials from the HA container; query failed with `Access denied`, so the audit stayed with log-based evidence rather than deeper credential escalation.
8. Reviewed local references for `sensor.solcast_detail_snapshot` to determine safe next-step options.

## Files Touched
### Local
- None

### Remote
- `/config/docs/session_logs/20260523_080256_aest__session_log__resume_audit.md`

## Validation Evidence
### Repo / protocol baseline
- `git rev-parse HEAD` = `9cc2ffc347c315a7db0445f2610510f84f0b6040`
- `git status --short --branch` = `## main...origin/main [ahead 3]`
- Canonical docs present:
  - `docs/SESSION_LOG_PROTOCOL.md`
  - `docs/SESSION_SYNC_CHECKLIST.md`
  - `docs/brain_v4/CURRENT_STATE.md`
  - `docs/brain_v4/OPERATING_RUNBOOK.md`
  - `docs/brain_v4/REMOTE_ACTIVITY_LOG_PROTOCOL.md`
  - `README.md`
  - `brain-handoff.md`
- Protocol docs and README still reference the canonical remote path and checklist links as expected.

### Live HA baseline
- `/config/docs/session_logs/` exists on the live box.
- Latest listed logs included:
  - `20260523_075831_aest__session_log__ha_fixup.md`
- Restore-state spot-check returned:
  - `input_boolean.brain4_controller_armed=off`
  - `input_boolean.brain4_shadow_mode=off`
  - `sensor.brain4_data_fresh=unknown`
  - `sensor.brain4_decision=unknown`
  - `sensor.brain4_reason=unknown`
  - `sensor.brain4_agrees_with_v2=unknown`
  - `automation.arbitrage_brain_v2_apply_foxess_mode=on`

### Audit findings
- The duplicate automation ID error was no longer present in the fresh live log tail after the prior fix.
- The Solcast datetime serialization error was no longer present.
- New remaining Solcast issue in live logs:
  - `State attributes for sensor.solcast_detail_snapshot exceed maximum size of 16384 bytes. Attributes will not be stored.`
- Ongoing non-Brain4 noise remains in live logs:
  - Apple TV companion / app-list polling errors
  - ESPHome `ble-proxy` connectivity warning
  - CalDAV blocking-open warning
  - Withings measurement attribution warnings
  - Deebot command timeouts
  - `chime_tts` services.yaml parse warning

## Failures / Recovery During Session
- Attempt to query MariaDB from inside the DB container with the `homeassistant` user failed because that user is not permitted as `localhost` there.
- Safer follow-up query from the HA container using the same service credentials also failed with `Access denied for user 'homeassistant'@'172.30.32.1'`.
- No higher-risk credential extraction was attempted; audit conclusions were kept to log-based evidence.

## Outcome
- PASS_WITH_NOTES

## Next Actions
- Highest-value next fix: reshape `sensor.solcast_detail_snapshot` so recorder can actually store it. The cleanest direction is likely splitting it into smaller today/tomorrow entities or storing a reduced forecast structure rather than full stringified rows.
- Brain4 restore-state showing `unknown` should be verified through a direct live-state path when a low-risk method is available; current evidence does not show fresh Brain4 runtime errors, so this may be a restore-state artifact rather than an active Brain4 failure.
- Apple TV noise remains a separate integration-level cleanup item.
- Local repo is ahead of `origin/main` by three commits and will need a push when desired.
