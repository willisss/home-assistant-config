# Session Log

1) Timestamp (AEST)
- 2026-05-25 10:53:36 AEST

2) Host/context
- Local repo: /Users/rich/HomeAssistant
- Remote host: Home Assistant via ssh alias ha
- Scope: Determine why Brain4 had gone to shadow mode

3) Scope
- Run session sync verification baseline
- Verify canonical remote session-log path
- Query recorder history for Brain4 cutover/shadow entities
- Inspect the live Brain4 apply package that owns cutover transitions
- Determine whether shadow mode was entered by explicit cutover logic or by decision logic

4) Actions performed
- Verified repo/protocol baseline locally
- Verified /config/docs/session_logs/ exists remotely and listed latest files
- Checked baseline Brain4 restore-state values
- Queried recorder history for:
  - input_boolean.brain4_shadow_mode
  - input_boolean.brain4_controller_armed
  - input_boolean.brain4_cutover_master
  - input_boolean.brain4_v2_apply_disabled_confirmed
  - automation.arbitrage_brain_v2_apply_foxess_mode
- Inspected the live Brain4 reverse-cutover automation in /config/packages/brain4_apply.yaml
- Queried recent cutover-master state history with context fields

5) Files touched (remote + local)
- Remote read:
  - /config/.storage/core.restore_state
  - /config/docs/session_logs/
  - /config/packages/brain4_apply.yaml
  - recorder DB via in-container query
- Remote write:
  - /config/docs/session_logs/20260525_105336_aest__session_log__brain4_shadow_mode_reason.md
- Local touched:
  - /private/tmp/query_shadow_mode_history.py
  - /private/tmp/query_cutover_context.py
  - /private/tmp/brain4_shadow_mode_reason.md

6) Validation evidence
- Live reverse-cutover automation (`Brain4 - Cutover Master OFF (Brain4 -> v2)`) explicitly does:
  1. turn off `input_boolean.brain4_controller_armed`
  2. turn on `input_boolean.brain4_shadow_mode`
  3. turn off `input_boolean.brain4_v2_apply_disabled_confirmed`
  4. turn on `automation.arbitrage_brain_v2_apply_foxess_mode`
- Recorder history shows shadow mode transitions happen together with cutover-master OFF events, for example:
  - 2026-05-23 13:47:14:
    - `input_boolean.brain4_cutover_master -> off`
    - `input_boolean.brain4_controller_armed -> off`
    - `input_boolean.brain4_shadow_mode -> on`
    - `input_boolean.brain4_v2_apply_disabled_confirmed -> off`
    - `automation.arbitrage_brain_v2_apply_foxess_mode -> on`
  - 2026-05-25 04:31:04: same pattern
  - 2026-05-25 08:55:31: same pattern
  - 2026-05-25 10:50:32: same pattern
- This proves the transition to shadow mode is not coming from Brain4 market logic; it is coming from the explicit reverse-cutover path.

Interpretation:
- Brain4 went to shadow mode because the cutover master switch was turned OFF.
- When that happens, the package intentionally hands control back to v2 and sets Brain4 to observation-only mode.
- In other words, `brain4_shadow_mode = on` is an operator/orchestration posture, not a self-chosen decision state.
- The remaining unknown is what turned `input_boolean.brain4_cutover_master` off on those occasions. The state history proves the shadow transition follows that switch change, but it does not by itself prove whether the switch was toggled manually, by another automation, or by startup reconciliation logic in every case.

7) Outcome
- PASS_WITH_NOTES

8) Next actions
- If desired, audit who/what is flipping `input_boolean.brain4_cutover_master` off on the recent 2026-05-25 instances.
- Treat any future `brain4_shadow_mode = on` event as a cutover/orchestration event first, not as Brain4 strategy logic.
