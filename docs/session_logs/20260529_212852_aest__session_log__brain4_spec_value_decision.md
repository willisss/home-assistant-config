# Session Log: Brain4 Spec Value Decision

1) Timestamp (AEST)
- 2026-05-29 21:28:52 AEST

2) Host/context
- Local workspace: /Users/rich/Documents/New project
- Remote HA host: ssh ha
- Scope: audit/decision only; no HA runtime/config changes made.

3) Scope
- Review the Brain4/design spec and decide the correct spec-aligned value for current bridge status/gap.

4) Actions performed
- Re-read design intent in arbitrage-brain-behaviour.md, brain-handoff.md, and brain-buy-sell-logic.md.
- Refreshed live Brain4 bridge inputs from HA recorder.
- Compared live implementation semantics to spec language: bridge is to the next credible refill opportunity, and stale EV data is a known source of exaggerated shortfalls.

5) Files touched
- Remote: /config/docs/session_logs/20260529_212852_aest__session_log__brain4_spec_value_decision.md
- Local temporary: /private/tmp/brain4_spec_value_decision_log.md
- No HA config/dashboard files changed.

6) Validation evidence
- Live values during review:
  - sensor.brain4_bridge_status = SHORT
  - sensor.brain4_bridge_gap_kwh = 1.86
  - sensor.brain4_bridge_required_kwh = 33.49
  - sensor.brain4_bridge_available_kwh = 31.63
  - sensor.brain4_hours_until_refill = 0.12 h
  - sensor.arb_ev_forecast_kwh = 25.9
  - sensor.ev_smart_expected_topup_kwh = 25.9
  - sensor.eva_battery_level = unknown
  - sensor.arb_hot_water_forecast_kwh = 4.0
  - input_number.brain4_large_load_allowance_kwh = 2.0
  - input_number.brain4_safety_buffer_kwh = 1.5
- Spec basis:
  - The bridge plans to the next credible refill opportunity rather than the whole future.
  - Expected loads should be before that refill opportunity.
  - EV is a large model-error source; stale Tesla data has historically caused exaggerated shortfalls.
- Spec-aligned recomputation excluding the full stale/not-time-windowed EV top-up:
  - required ~= (0.719 * 0.12) + 4.0 + 2.0 + 1.5 = 7.59 kWh
  - available ~= 31.63 kWh
  - gap ~= -24.04 kWh
  - status under current hysteresis thresholds should be SURPLUS.

7) Outcome
- PASS_WITH_NOTES

8) Next actions
- Patch Brain4 bridge required logic so EV/hot-water/large-load forecasts are horizon-aware and stale EV data is excluded/degraded.
- Consider renaming SURPLUS/COVERED semantics if dashboard language should distinguish bridge-safety surplus from export-authorized surplus.

Decision
- The correct spec-aligned current bridge value is not SHORT. It should be SURPLUS, with a gap around -24 kWh, because the current SHORT is caused by counting a full 25.9 kWh EV top-up despite a next-refill horizon of about 7 minutes and unknown Tesla SoC.
