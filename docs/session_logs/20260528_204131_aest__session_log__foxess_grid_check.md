# Session Log

- Timestamp (AEST): 2026-05-28 20:41:31 AEST
- Host/context: local workspace /Users/rich/Documents/New project, live HA reached via ssh ha
- Scope: check whether the FoxESS currently appears to have lost grid

## Actions performed

1. Ran session sync baseline and remote log-path check.
2. Checked live/persisted Brain4 and FoxESS-related restore-state values.
3. Attempted recorder and recent-log cross-checks for FoxESS grid indicators.

## Files touched

### Remote read
- /config/.storage/core.restore_state
- /config/docs/session_logs/20260528_204131_aest__session_log__foxess_grid_check.md

### Local
- none

## Validation evidence

- Restore-state at inspection:
  - sensor.brain4_grid_lost=True
  - sensor.fox_rvolt=MISSING
  - sensor.fox_eps_rvolt=MISSING
  - sensor.fox_grid_consumption=MISSING
  - sensor.fox_home_load_power=0.775
  - sensor.brain4_data_fresh=False
  - sensor.brain4_decision=Self Use
  - sensor.brain4_reason=SAFE_HOLD stale=sensor.fox_grid_net_power~38m
- Additional recorder/log cross-check attempts did not return stronger live evidence in this session.

## Outcome

PASS_WITH_NOTES

## Next actions

1. Treat the current indication as likely grid loss or FoxESS telemetry loss until disproven.
2. If needed, verify directly in the HA UI or on the inverter for authoritative live status.

## Failures and recovery

- Recorder/log pulls were not conclusive in this session, so the answer relies primarily on current restore-state indicators.
