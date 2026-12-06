# Session Log

1) Timestamp (AEST)
- 2026-05-25 08:08:03 AEST

2) Host/context
- Local repo: /Users/rich/HomeAssistant
- Remote host: Home Assistant via ssh alias ha
- Scope: Examine the full pre-04:00 battery trajectory and assess whether the low battery indicates a Brain4 defect

3) Scope
- Run session sync verification baseline
- Verify live Brain4 baseline states and remote log path
- Query recorder-backed snapshot sensors across the full 2026-05-24 12:00 -> 2026-05-25 04:05 AEST window
- Inspect charge-power helper values for sanity
- Determine whether the low SoC is better explained by Brain4 logic or by physical/inverter behavior

4) Actions performed
- Verified repo identity and canonical protocol docs exist locally
- Verified /config/docs/session_logs/ exists remotely and listed latest files
- Checked baseline Brain4 control states from /config/.storage/core.restore_state
- Queried recorder-backed sensors `sensor.arbitrage_brain_v2_snapshot` and `sensor.brain4_shadow_snapshot` from inside the Home Assistant container using the configured recorder DB URL internally without printing secrets
- Reconstructed a 30-minute battery trajectory from 12:00 AEST through 04:00 AEST
- Checked current configured Brain4/FoxESS force-charge helper values in restore_state

5) Files touched (remote + local)
- Remote read:
  - /config/.storage/core.restore_state
  - /config/docs/session_logs/
  - recorder DB via in-container query
- Remote write:
  - /config/docs/session_logs/20260525_080803_aest__session_log__full_pre_4am_battery_trajectory.md
- Local touched:
  - /private/tmp/query_pre4_trajectory_local.py
  - /private/tmp/query_full_pre4_trajectory_local.py
  - /private/tmp/full_pre4_battery_trajectory.md

6) Validation evidence
- Baseline states from restore_state:
  - input_boolean.brain4_controller_armed = on
  - input_boolean.brain4_shadow_mode = off
  - automation.arbitrage_brain_v2_apply_foxess_mode = off
- Configured charge helpers:
  - input_number.brain4_charge_kw = 9.9
  - number.fox_force_charge_power = 9.9
- Reconstructed battery trajectory (AEST):
  - 12:00 -> SoC 56 | v2 work_mode Force Charge | Brain4 Force Charge | buy 0.10
  - 16:00 -> SoC 40 | v2 work_mode Force Charge | Brain4 Force Charge | buy 0.18
  - 16:30 -> SoC 39 | v2 work_mode Self Use | Brain4 Self Use | HOLD_SHADOW | buy 0.38
  - 18:00 -> SoC 34 | v2 work_mode Self Use | Brain4 Self Use | HOLD_SHADOW | buy 0.40
  - 20:00 -> SoC 26 | v2 work_mode Self Use | Brain4 Self Use | HOLD_SHADOW | buy 0.38
  - 21:30 -> SoC 19 | v2 work_mode Force Charge | Brain4 Force Charge | BUY_SHADOW | buy 0.19
  - 22:00 -> SoC 17 | v2 work_mode Force Charge | Brain4 Force Charge | BUY_SHADOW | buy 0.19
  - 00:00 -> SoC 14 | v2 work_mode Force Charge | Brain4 Force Charge | BUY_SHADOW | buy 0.18
  - 02:00 -> SoC 11 | v2 work_mode Force Charge | Brain4 Force Charge | BUY_SHADOW | buy 0.17
  - 04:00 -> SoC 8  | v2 work_mode Force Charge | Brain4 Force Charge | BUY_SHADOW | buy 0.18
- Summary points:
  - max SoC in the analysed window: 56
  - min SoC in the analysed window: 8
  - the battery did not suddenly collapse at 04:00; it trended downward for many hours

Interpretation:
- The low battery was not a one-moment 04:00 event. It was a long decline from 56 at 12:00 to 8 at 04:00.
- Brain4 was calling for Force Charge during the cheap-price windows both earlier in the day and again from 21:30 onward.
- The surprising part is that SoC still fell even while work_mode was already `Force Charge` and the configured charge target was the maximum 9.9 kW.
- That weakens the case for a simple Brain4 decision defect. The controller was asking for charging, not draining.
- The stronger possibilities are:
  - physical load exceeded effective charge/import capability
  - the inverter did not actually deliver the requested net charging behavior despite being in Force Charge
  - some upstream operational constraint or load pattern pulled SoC down faster than the charge path could recover it
- There is still a possible strategy/tuning question in the 16:05-21:25 window, where the system held Self Use while prices were high and SoC fell from ~40 to ~19. But even before and after that window, Force Charge did not produce rising SoC, so the deeper issue does not look like a single bad Brain4 call.

7) Outcome
- PASS_WITH_NOTES

8) Next actions
- Treat this as evidence against a simple “Brain4 drained the battery at 4am” theory.
- For root cause, inspect inverter-native power/import/battery-flow logs around the same window to determine why SoC fell while Force Charge was active.
- If we want to critique Brain4 strategy, focus on whether entering the expensive-price evening window at ~40% was already too low for the required overnight bridge, but keep that separate from the physical question of why Force Charge failed to arrest the decline.
