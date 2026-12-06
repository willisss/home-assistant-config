# Session Log

1) Timestamp (AEST)
- 2026-05-25 08:01:56 AEST

2) Host/context
- Local repo: /Users/rich/HomeAssistant
- Remote host: Home Assistant via ssh alias ha
- Scope: Diagnose how the battery reached a very low SoC before the 2026-05-25 ~04:02 AEST inverter/breaker event, and whether that indicates a Brain4 defect

3) Scope
- Run session sync verification baseline
- Verify live Brain4 baseline states and remote log path
- Inspect Brain4 saved traces and prior session logs for pre-outage decision posture
- Determine whether low battery appears caused by Brain4 logic or whether Brain4 was reacting to an existing energy deficit

4) Actions performed
- Verified repo identity and canonical protocol docs exist locally
- Verified /config/docs/session_logs/ exists remotely and listed latest files
- Checked baseline Brain4 control states from /config/.storage/core.restore_state
- Copied /config/.storage/trace.saved_traces locally for safe parsing
- Parsed the latest Brain4 periodic decision snapshots around 04:00 AEST
- Read the earlier overnight Brain4 review session log for context on the engine's overnight posture pattern
- Compared pre-outage Brain4 desired mode, previous mode, reason, bridge gap, prices, and fast SoC

5) Files touched (remote + local)
- Remote read:
  - /config/.storage/core.restore_state
  - /config/.storage/trace.saved_traces
  - /config/docs/session_logs/
  - /config/docs/session_logs/20260523_072830_aest__session_log__brain_overnight_review.md
- Remote write:
  - /config/docs/session_logs/20260525_080156_aest__session_log__low_battery_diagnosis.md
- Local touched:
  - /private/tmp/trace.saved_traces.json
  - /private/tmp/brain_low_battery_diagnosis.md

6) Validation evidence
- Baseline states from restore_state:
  - input_boolean.brain4_controller_armed = on
  - input_boolean.brain4_shadow_mode = off
  - automation.arbitrage_brain_v2_apply_foxess_mode = off
- Brain4 periodic snapshot at 2026-05-25 04:00:00 AEST:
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
- Brain4 periodic snapshot at 2026-05-25 04:05:00 AEST:
  - desired_mode = Self Use
  - previous_mode = unavailable
  - reason = SAFE_HOLD_STALE
  - shadow_decision = Force Charge
  - shadow_reason = SAFE_HOLD stale=sensor.fox_rpower~2m
  - fast_soc_pct = 6.9
- Prior overnight Brain4 review (2026-05-23 reference pattern) showed the system can hold Force Charge coherently all night when it believes there is a large bridge shortfall; that review is useful context for interpreting the same BUY_SHADOW / SHORT posture here.

Interpretation:
- Immediately before the 04:02 event, Brain4 was not trying to discharge or sell; it was already commanding Force Charge.
- The battery being at ~7% fast SoC is therefore better explained as a pre-existing energy deficit that Brain4 was trying to recover, not one it was actively creating in that moment.
- The strongest evidence against a simple Brain4 defect is that both desired_mode and previous_mode were Force Charge at 04:00; the live control path had already pivoted into recovery behavior.
- The available traces do not show how the battery got low earlier in the night/day, only that by 04:00 the controller recognized the deficit and was trying to fill it.
- If there is a defect here, it is more likely to be upstream of that moment: e.g. insufficient earlier charging opportunity, constrained charge power, heavy house load, or a model/tuning issue that let the system enter the overnight window under-reserved. The current evidence does not prove any of those yet.

7) Outcome
- PASS_WITH_NOTES

8) Next actions
- Treat the low battery as not-yet-proven Brain4 logic failure.
- For root cause, inspect earlier battery trajectory / inverter power history before 04:00 using recorder or inverter-native logs if available.
- If a tuning review is wanted, focus on whether Brain4 entered the overnight window under-reserved rather than on the 04:00 Force Charge decision itself.
