# Session Log

- Timestamp (AEST): 2026-05-29 20:33:06 AEST
- Host/context: local workspace /Users/rich/Documents/New project, live HA reached via ssh ha
- Scope: get up to speed on workspace protocols/capabilities and investigate Brain4 performance over the last 12 hours

## Actions performed

1. Ran session sync baseline:
   - repo identity
   - canonical docs existence
   - protocol docs review
   - remote session-log path check
2. Checked remote HA session logs for newer operational context.
3. Read the latest FoxESS grid-status session note from 2026-05-28.
4. Queried live Brain4/FoxESS restore-state baseline.
5. Queried MariaDB recorder for the last 12 hours of:
   - Brain4 shadow snapshots
   - v2 snapshots
   - FoxESS work mode
   - battery SoC
   - house load
   - Brain4 grid-loss state
   - Brain4 cutover posture booleans
6. Reviewed HA logs around the Brain4 drop-out window.

## Files touched

### Remote read
- /config/.storage/core.restore_state
- /config/docs/session_logs/20260528_204131_aest__session_log__foxess_grid_check.md
- MariaDB recorder tables: states, states_meta, state_attributes
- HA container logs

### Remote written
- /config/docs/session_logs/20260529_203306_aest__session_log__brain4_12h_performance.md

### Local
- none

## Validation evidence

- Current live baseline:
  - sensor.brain4_data_fresh=True
  - sensor.brain4_decision=Self Use
  - sensor.brain4_reason=HOLD_SHADOW bridge=SHORT gap=1.63 buy=0.34 sell=0.09
  - sensor.brain4_agrees_with_v2=True
  - input_boolean.brain4_cutover_master=off
  - input_boolean.brain4_controller_armed=off
  - input_boolean.brain4_shadow_mode=on
  - automation.arbitrage_brain_v2_apply_foxess_mode=on
  - sensor.brain4_grid_lost=False, reason=GRID_OK, grid_voltage=237.4, eps_voltage=236.8
- Last 12h Brain4 snapshot aggregate:
  - 145 snapshots from 08:35 to 20:30
  - decision Self Use: 102 snapshots
  - decision Force Charge: 42 snapshots
  - decision unknown: 1 snapshot
  - data_fresh true: 129 snapshots
  - data_fresh false: 15 snapshots
  - data_fresh unknown: 1 snapshot
  - agrees_with_v2 true: 100 snapshots
  - agrees_with_v2 false: 44 snapshots
- Brain4 control posture from snapshots:
  - shadow=on, controller_armed=off: 131 snapshots
  - shadow=off, controller_armed=on: 14 snapshots
- Grid-loss transitions:
  - 08:33 brain4_grid_lost=True
  - 09:49 brain4_grid_lost=False
  - 10:53 unknown during HA restart/setup
  - 10:55 False
- Battery SoC trajectory:
  - 08:00 hour: 34%
  - 09:00 hour: 35-37%
  - 10:00 hour: 38-62%
  - 11:00 hour: 63-73%
  - 12:00 hour: 71-78%
  - 13:00 hour: 79-96%
  - 14:00 hour: 97-99%
  - 15:00 hour: 100%
  - 20:00 hour: 90%
- Cutover/control timeline:
  - 09:54 Brain4 cutover master on, v2 apply off, shadow off, controller armed on
  - 10:53 HA restart/setup window, Brain4 effective mode and write gate became unknown
  - 10:53 v2 apply automation came back on
  - 10:56 cutover master off, controller armed off, shadow mode on, v2 confirm off
  - from 11:00 onward v2 apply automation controlled FoxESS
- HA logs around 10:52-10:53 show a Home Assistant startup/setup sequence.

## Outcome

PASS_WITH_NOTES

## Next actions

1. Reapply or verify the Brain4 startup hardening so HA restart with cutover master on restores full cutover posture instead of reverting to v2.
2. Consider alerting when Brain4 falls out of cutover while the user expected it live.
3. Treat the morning low SoC as primarily grid-loss/recovery plus control-posture behaviour, not as evidence that Brain4 remained live and made bad evening decisions.

## Open risks

- Local workspace has no git remote configured.
- Some recorder queries are based on snapshot entities rather than direct live HA API state.
- Brain4 was not live-control for most of the reviewed period, so the performance assessment is partly a v2-control assessment.
