# Session Log: Brain4 Spec Comparison

1) Timestamp (AEST)
- 2026-05-29 21:24:34 AEST

2) Host/context
- Local workspace: /Users/rich/Documents/New project
- Remote HA host: ssh ha
- Scope: audit/comparison only; no HA runtime/config changes made.

3) Scope
- Compare live Brain4 bridge/decision behavior against the design intent and explain why bridge status is SHORT.

4) Actions performed
- Ran protocol baseline: repo identity, canonical docs existence, and remote session log path check.
- Located design/intent docs:
  - solar-brain-analysis-package-2026-05-19/docs/arbitrage-brain-behaviour.md
  - solar-brain-analysis-package-2026-05-19/docs/brain-handoff.md
  - solar-brain-analysis-package-2026-05-19/docs/brain-buy-sell-logic.md
  - local/remote Brain4 CURRENT_STATE and OPERATING_RUNBOOK
- Read live implementation from:
  - /config/packages/brain4_shadow.yaml
  - /config/packages/brain4_apply.yaml
- Pulled current Brain4 bridge/decision states and component inputs from MariaDB recorder.

5) Files touched
- Remote: /config/docs/session_logs/20260529_212434_aest__session_log__brain4_spec_comparison.md
- Local temporary: /private/tmp/brain4_spec_comparison_log.md
- No HA config/dashboard files changed.

6) Validation evidence
- Current live values:
  - sensor.brain4_bridge_status = SHORT
  - sensor.brain4_bridge_gap_kwh = 1.82, raw_gap_kwh=1.82, physical_charge_headroom_kwh=4.40
  - sensor.brain4_bridge_required_kwh = 33.49
  - sensor.brain4_bridge_available_kwh = 31.67
  - sensor.brain4_usable_battery_kwh = 31.60
  - sensor.brain4_conservative_solar_until_refill_kwh = 0.07
  - sensor.brain4_hours_until_refill = 0.13
  - sensor.brain4_house_load_rolling_kw = 0.704
  - sensor.arb_ev_forecast_kwh = 25.9
  - sensor.arb_hot_water_forecast_kwh = 4.0
  - input_number.brain4_large_load_allowance_kwh = 2.0
  - input_number.brain4_safety_buffer_kwh = 1.5
  - sensor.eva_battery_level = unknown
  - sensor.ev_smart_expected_topup_kwh = 25.9
  - input_boolean.ev_smart_charging_enabled = on
  - sensor.brain4_decision = Self Use
  - sensor.brain4_effective_desired_mode = Self Use
  - sensor.brain4_write_gate_open = True
- Reconstructed bridge required formula from live template:
  - (0.704 kW * 0.13 h) + 4.0 kWh hot water + 25.9 kWh EV + 2.0 kWh large load + 1.5 kWh safety = about 33.49 kWh
- Reconstructed available formula:
  - 31.60 kWh usable battery + 0.07 kWh conservative solar = 31.67 kWh
- Difference = 1.82 kWh short, so live SHORT is mathematically consistent with implementation.

7) Outcome
- PASS_WITH_NOTES

8) Next actions
- Decide whether to patch Brain4 bridge semantics so EV/hot-water/large-load forecasts are time-windowed or event-windowed rather than always fully counted before the next refill.
- Decide whether a bridge short should override the trade-target SoC cap. Current logic blocks Force Charge when SoC is above brain4_trade_target_soc, even if bridge is SHORT.
- Consider removing stale v2 comparison attributes from Brain4 Decision now that v2 is retired.

Key finding
- The SHORT state is not a sensor glitch. It is caused by design/implementation drift: Brain4 counts the full EV forecast and full hot-water forecast in the bridge requirement even though the next refill window is only about 0.13 hours away.
