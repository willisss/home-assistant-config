# Session Log: Brain v2 Disable Plan

1) Timestamp (AEST)
- 2026-05-29 20:36:32 AEST

2) Host/context
- Local workspace: /Users/rich/Documents/New project
- Remote HA host accessed as: ssh ha
- Scope is planning only; no live HA/runtime changes performed in this session.

3) Scope
- Produce a surgical plan to hard-disable or remove Brain v2 without breaking Brain4 control gates or restart recovery.

4) Actions performed
- Reviewed current operational context from recent Brain4 audit/session state.
- Applied Home Assistant best-practice guidance: avoid direct .storage edits, prefer reversible disable first, validate config before restart, and account for entity dependencies before removing automations.
- Identified critical sequencing risk: Brain4 currently references the v2 apply automation state, so deleting the v2 automation before updating Brain4 gates could close Brain4's write gate.

5) Files touched
- Remote: /config/docs/session_logs/20260529_203632_aest__session_log__brain_v2_disable_plan.md
- Local temporary: /private/tmp/brain_v2_disable_plan_log.md

6) Validation evidence
- Remote session log path created under canonical /config/docs/session_logs/ path.
- This was a no-change planning session, so no Home Assistant config validation or restart was required.

7) Outcome
- PASS_WITH_NOTES

8) Next actions
- Execute in phases: inventory references, patch Brain4 gates/startup rollback so v2 absence is safe, disable v2 apply automation, validate/restart, then optionally remove/archive the v2 apply automation block and update docs/dashboard.
- Do not delete Brain v2 apply automation until Brain4 no longer depends on its entity state being exactly off.
