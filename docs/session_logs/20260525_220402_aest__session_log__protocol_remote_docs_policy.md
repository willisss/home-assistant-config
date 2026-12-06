# Session Log

- Timestamp (AEST): 2026-05-25 22:04:02 AEST
- Host/context: local workspace /Users/rich/Documents/New project, live HA reached via ssh ha
- Scope: update local protocol docs so future sessions check remote HA docs and mirror remote-only documentation locally where practical

## Actions performed

1. Ran session sync baseline and remote HA log-path check.
2. Confirmed live Brain4 baseline state before doc changes.
3. Updated local protocol and operating docs to explicitly require remote-doc awareness.
4. Added a top-level README note so future AI orientation starts with the remote-doc assumption.
5. Did not change live Home Assistant configuration.

## Files touched

### Local
- /Users/rich/Documents/New project/README.md
- /Users/rich/Documents/New project/docs/SESSION_LOG_PROTOCOL.md
- /Users/rich/Documents/New project/docs/SESSION_SYNC_CHECKLIST.md
- /Users/rich/Documents/New project/docs/brain_v4/OPERATING_RUNBOOK.md
- /Users/rich/Documents/New project/docs/brain_v4/CURRENT_STATE.md

### Remote
- /config/docs/session_logs/20260525_220402_aest__session_log__protocol_remote_docs_policy.md

## Validation evidence

- Sync baseline passed:
  - pwd -> /Users/rich/Documents/New project
  - git rev-parse --is-inside-work-tree -> true
  - git branch --show-current -> main
  - git rev-parse HEAD -> 5f2c4a0f299f8e0592df26a9c3744a760cf111f5
- Remote log path exists and is readable.
- Live Brain4 baseline:
  - sensor.brain4_data_fresh=True
  - sensor.brain4_decision=Force Charge
  - sensor.brain4_reason=BUY_SHADOW bridge=SHORT gap=14.55 buy=0.18
  - sensor.brain4_agrees_with_v2=False
  - automation.arbitrage_brain_v2_apply_foxess_mode=off
  - input_boolean.brain4_shadow_mode=off
  - input_boolean.brain4_controller_armed=on
- Local diff confirms new guidance now exists in:
  - README.md
  - docs/SESSION_LOG_PROTOCOL.md
  - docs/SESSION_SYNC_CHECKLIST.md
  - docs/brain_v4/OPERATING_RUNBOOK.md
  - docs/brain_v4/CURRENT_STATE.md

## Outcome

PASS_WITH_NOTES

## Next actions

1. Commit these protocol doc changes locally if they should become durable repo policy.
2. Consider mirroring the new remote power-event and DNSP docs into the local repo, since those are exactly the kind of remote-only operational notes this policy is meant to catch.

## Failures and recovery

- No substantive failures during this documentation update session.
