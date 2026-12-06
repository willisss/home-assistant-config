# Session Log

1) Timestamp (AEST)
- 2026-05-25 07:43:58 AEST

2) Host/context
- Local repo: /Users/rich/HomeAssistant
- Remote host: Home Assistant via ssh alias ha
- Scope: Investigate inverter/battery load-state immediately before the 2026-05-25 ~04:02 AEST power-path/breaker event

3) Scope
- Run session sync verification baseline
- Inspect live HA trace store and restore-state
- Reconstruct Brain4/FoxESS commanded state immediately before outage onset
- Correlate with previously observed multi-device reachability failures

4) Actions performed
- Verified repo identity and canonical protocol docs exist locally
- Verified /config/docs/session_logs/ exists remotely and listed latest files
- Checked baseline Brain4 control states from /config/.storage/core.restore_state
- Inspected /config/.storage/trace.saved_traces for Brain4 periodic snapshot and apply traces spanning 04:00-04:20 AEST
- Extracted pre-outage Brain4 decision snapshot at 04:00 AEST and the first safety fallback transition at 04:03:13 AEST

5) Files touched (remote + local)
- Remote read:
  - /config/.storage/core.restore_state
  - /config/.storage/trace.saved_traces
  - /config/docs/session_logs/
- Remote write:
  - /config/docs/session_logs/20260525_074358_aest__session_log__pre_4am_inverter_state.md
- Local touched:
  - /private/tmp/pre_4am_inverter_state_log.md

6) Validation evidence
- Baseline states from restore_state:
  - input_boolean.brain4_controller_armed = on
  - input_boolean.brain4_shadow_mode = off
  - automation.arbitrage_brain_v2_apply_foxess_mode = off
- Trace evidence at 2026-05-25 04:00:00 AEST (periodic Brain4 decision snapshot):
  - desired_mode = Force Charge
  - previous_mode = Force Charge
  - reason = AUTO_FORCE_CHARGE
  - shadow_decision = Force Charge
  - shadow_reason = BUY_SHADOW bridge=SHORT gap=33.41 buy=0.18
  - bridge_status = SHORT
  - bridge_gap_kwh = 33.41
  - fast_soc_pct = 7.0
  - import_price = 0.18
  - export_price = 0.08
  - v2_decision = Self Use
- Trace evidence at 2026-05-25 04:03:13 AEST (effective desired mode transition):
  - from_state = Force Charge
  - to_state = Self Use
  - fallback reason = SAFE_HOLD_STALE
  - data_fresh changed true -> false
  - shadow_decision still = Force Charge
- Interpretation:
  - Immediately before the outage, FoxESS was already in Force Charge, and Brain4 still wanted Force Charge.
  - The safety fallback to Self Use happened after telemetry freshness failed, not before.

7) Outcome
- PASS_WITH_NOTES

8) Next actions
- If deeper root-cause work is needed, correlate this commanded Force Charge state with inverter-side local logs or breaker/load telemetry to determine whether charging contributed to the breaker trip.
- Keep treating the event as primarily a power-path/infrastructure interruption unless independent electrical evidence says otherwise.
