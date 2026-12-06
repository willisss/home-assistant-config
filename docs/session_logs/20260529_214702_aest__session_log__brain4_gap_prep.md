# Session Log - Brain4 Gap Prep

## Timestamp (AEST)
2026-05-29 21:47:02 AEST

## Host/context
- Local workspace: `/Users/rich/Documents/New project`
- Git HEAD: `5f2c4a0f299f8e0592df26a9c3744a760cf111f5`
- Remote HA host: `ha` / `192.168.1.9`
- Scope: Prep audit for remaining Brain4 design-vs-live implementation gaps after bridge horizon correction.

## Actions performed
- Reviewed current live Brain4 behavior and previously gathered spec excerpts.
- Inspected live `/config/packages/brain4_apply.yaml` around the apply automation setpoint path.
- Searched live HA packages and automation/script files for `brain4_max_grid_draw`, `max_grid_draw`, and `grid_draw` references.
- Classified remaining Brain4 gaps into safety, model correctness, sell logic, observability, and cleanup.
- No runtime or configuration changes were made in this session.

## Files touched
- Remote: none changed.
- Local: none changed by this audit.
- Existing local modified docs were observed but not edited in this audit: `README.md`, `docs/SESSION_LOG_PROTOCOL.md`, `docs/SESSION_SYNC_CHECKLIST.md`, `docs/brain_v4/CURRENT_STATE.md`, `docs/brain_v4/OPERATING_RUNBOOK.md`.

## Validation evidence
- Canonical remote log path exists: `/config/docs/session_logs/`.
- Latest remote logs before this audit included:
  - `20260529_213513_aest__session_log__brain4_bridge_horizon_patch.md`
  - `20260529_212852_aest__session_log__brain4_spec_value_decision.md`
  - `20260529_212434_aest__session_log__brain4_spec_comparison.md`
- Apply automation evidence:
  - `charge_kw` is sourced directly from `input_number.brain4_charge_kw`.
  - `number.fox_force_charge_power` is set to `{{ charge_kw }}`.
  - Search found no active `brain4_max_grid_draw` or `max_grid_draw` cap reference in `/config/packages`, `/config/automations.yaml`, or `/config/scripts.yaml`.
- Previously validated live post-patch state remained the baseline for this prep:
  - `sensor.brain4_bridge_status=SURPLUS`
  - `sensor.brain4_write_gate_open=True`
  - Brain v2 apply retired/off, Brain4 armed/full cutover.

## Outcome
PASS_WITH_NOTES

## Next actions
1. Patch or explicitly document the missing Brain4 grid-draw cap before further autonomy changes.
2. Add solar-aware refill horizon using time-bucketed forecast data rather than Amber-only refill slots.
3. Replace crude flexible-load proration with event-aware EV/hot-water/large-load inclusion.
4. Rebuild Brain4 sell authorization from cost basis, replacement risk, and solar-spill conditions before enabling battery selling.
5. Add wait-for-better-buy logic and clarify whether trade target SoC can block bridge-safety charging.
6. Split raw bridge gap from actionable/fillable charge gap, and improve freshness/model-confidence diagnostics.
7. Remove or rename remaining v2 comparison artifacts once no longer useful.
