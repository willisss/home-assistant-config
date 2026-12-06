# Session Log

- Timestamp (AEST): 2026-05-25 17:23:37 AEST
- Host/context: local workspace /Users/rich/Documents/New project, live HA reached via ssh ha
- Scope: draft a cautious local Shelly Wi-Fi watchdog script for the deck-light recovery use case

## Actions performed

1. Ran the session sync verification baseline:
   - repo identity checks
   - canonical docs existence checks
   - protocol signature checks
   - remote /config/docs/session_logs/ existence and latest-file listing
   - live Brain4 baseline spot-check via HA restore-state
2. Investigated the workspace and chose a repo-local docs location for the Shelly artifact.
3. Added docs/shelly/shelly_wifi_watchdog.js.
4. Added docs/shelly/README.md with install notes, defaults, and limitations.
5. Corrected the script design to use Shelly RPC/KVS calls rather than imagined local storage helpers.
6. Did not make any live Home Assistant configuration changes.

## Files touched

### Local
- /Users/rich/Documents/New project/docs/shelly/shelly_wifi_watchdog.js
- /Users/rich/Documents/New project/docs/shelly/README.md

### Remote
- /config/docs/session_logs/20260525_172337_aest__session_log__shelly_watchdog_script.md

## Validation evidence

- Repo baseline:
  - pwd -> /Users/rich/Documents/New project
  - git rev-parse --is-inside-work-tree -> true
  - git branch --show-current -> main
  - git rev-parse HEAD -> 66fa9591e5d1abe0fcc518799ef6e7cbea8e172b
- Canonical docs confirmed present in repo.
- Protocol signature confirmed:
  - canonical remote log path /config/docs/session_logs/
  - filename pattern YYYYMMDD_HHMMSS_aest__session_log(.md or __<scope>.md) documented
  - README.md links to docs/SESSION_LOG_PROTOCOL.md and docs/SESSION_SYNC_CHECKLIST.md
- Remote HA logging path confirmed present.
- Latest remote logs listed successfully.
- Live Brain4 baseline spot-check:
  - sensor.brain4_data_fresh=True
  - sensor.brain4_decision=Self Use
  - sensor.brain4_reason=HOLD_SHADOW bridge=SHORT gap=9.72 buy=0.38 sell=0.12
  - sensor.brain4_agrees_with_v2=True
  - automation.arbitrage_brain_v2_apply_foxess_mode=off
  - input_boolean.brain4_shadow_mode=off
  - input_boolean.brain4_controller_armed=on
- Script review:
  - verified final file contents locally after patching
  - verified companion README locally after patching

## Outcome

PASS_WITH_NOTES

## Next actions

1. Paste docs/shelly/shelly_wifi_watchdog.js into the Shelly script UI.
2. Let it run with defaults for several days before tightening thresholds.
3. If the deck Shelly still disappears while mains power is present, consider increasing observability first rather than making the watchdog more aggressive.

## Failures and recovery

- Initial SSH attempts from the sandbox failed with Operation not permitted.
- Re-ran the HA checks with approved escalated SSH access via the ha alias.
- A first restore-state one-liner had quoting mistakes; corrected and reran successfully.
