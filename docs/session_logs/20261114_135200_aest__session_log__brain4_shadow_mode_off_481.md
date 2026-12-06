# Session log — Brain4 shadow mode off after ranked window fix (Task 481, early actuation)

- **Timestamp:** 2026-11-14 13:52 AEST (switch at 13:51:43 AEST)
- **AI-WRITE-SYNC:** ochre-gannet-rudder-4418 (previous observed: garnet-plover-tiller-5207)
- **Work Item:** Azure Boards Task #481 (User Story #479, Feature #478)
- **Host/context:** Claude Code on Rich's Mac; one Core REST service call over SSH.
- **Scope:** `input_boolean.brain4_shadow_mode` on -> off, 12 minutes after the Task 480 deploy,
  on Rich's explicit instruction in session ("yolo - i'm happy to let the live brain run";
  accepted worst case a few dollars). No configuration or package change.

## State after the switch (13:51:48 AEST)

- shadow_mode `off`, controller_armed `on`, data_fresh `True`.
- decision `Self Use`, reason `SELF_USE buy=0.184 sell=0.137 soc=60 bridge=SURPLUS`,
  effective_desired_mode `Self Use`, `select.fox_work_mode` `Self Use`.
- ranked sell window: 6 slots, in_sell_window False (no ranked slot current), best 43.8 c.

## Files touched

- Local: this log. Remote: mirror at
  `/config/docs/session_logs/20261114_135200_aest__session_log__brain4_shadow_mode_off_481.md`.
- Live helper state: `input_boolean.brain4_shadow_mode` on -> off.

## Rollback

Turn `input_boolean.brain4_shadow_mode` on. Package rollback as in the 13:45 log.

## Outcome

PASS. Brain4 is actuating with the repaired ranked windows. First expected effect: RANKED_SELL /
Force Discharge during this evening's 17:30–20:30 feed-in forecast (36–68 c) if the replacement
risk, cost basis and SoC floor gates also pass; the apply layer's cooldown and safety returns
remain in force.

## Next actions

- Task 481 soak now observes live actuation: review `brain4_decision_log` events and
  `select.fox_work_mode` history for tonight and tomorrow's buy trough.
