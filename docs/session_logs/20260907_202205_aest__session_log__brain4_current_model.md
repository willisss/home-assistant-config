# Session Log — Brain4 current-model guide

**Timestamp:** 2026-09-07 20:22:05 AEST

**AI-WRITE-SYNC:** `cerulean-quail-chronometer-6402`

**Host/context:** Local Home Assistant workspace `/Users/rich/HomeAssistant`;
the guide was derived from the active version-controlled Brain4/EV packages and
the read-only live snapshot recorded at 20:01 AEST. No configuration, helper,
automation, service, or physical actuator changed.

## Scope

Create one concise current-model document that explains the active Brain4 and
EV control loops without requiring a reader to assemble the answer from dated
reviews and forensic notes.

## Baseline

- Observed prior marker `marigold-pipit-gyroscope-5928` from commit `9d91a44`
  and the corresponding documentation-refresh session log.
- New marker family `cerulean-quail-chronometer` was absent from the worktree
  and all Git commit messages before the first edit.
- Baseline `brain4_documentation_audit.py`: PASS (63 helpers and 218 documented
  exact entity references).

## Actions performed

- Added `CURRENT_MODEL.md`, a current operational guide for inputs, ordered
  battery decisions, apply safeguards, EV control, shadow authority, current
  limits, and a one-minute health check.
- Linked the guide from `START_HERE.md` and `HISTORICAL_INDEX.md`.
- Corrected `BRAIN4_INTERFACE.md`: the EV-decontaminated overnight-load sensor
  is a promoted live input to `brain4_overnight_required_kwh` when valid, with
  an old-formula fallback; it is not wholly observation-only.

## Files touched

- Local canonical: `docs/START_HERE.md`, `docs/brain_v4/CURRENT_MODEL.md`,
  `docs/brain_v4/HISTORICAL_INDEX.md`, and `docs/brain_v4/BRAIN4_INTERFACE.md`.
- Local/live mirror: `config/docs/START_HERE.md`,
  `config/docs/brain_v4/CURRENT_MODEL.md`,
  `config/docs/brain_v4/HISTORICAL_INDEX.md`,
  `config/docs/brain_v4/BRAIN4_INTERFACE.md`, and this session log.
- Remote: the same mirrored documentation and session-log paths under
  `/config/docs/`.

## Validation evidence

- Active decision source inspected directly: its ordered branches are stale
  return, insurance canary, bridge, guarded sells, buys, solar spill,
  pre-charge, EV protection, then `Self Use` default.
- Active apply source inspected directly: it is the sole `select.fox_work_mode`
  writer and refuses unsafe Force Charge with a `Self Use` safety return.
- Canonical/mirror parity passed for `CURRENT_MODEL.md`, `START_HERE.md`,
  `HISTORICAL_INDEX.md`, and `BRAIN4_INTERFACE.md`.
- `python3 config/scripts/brain4_documentation_audit.py`: PASS (63 helpers,
  218 documented exact entity references).
- `git diff --check`: PASS.

## Outcome

**PASS.** The current model is now documented in one short operational guide;
historical evidence remains preserved and explicitly routed.

## Next actions

1. Use `CURRENT_MODEL.md` as the first model-comprehension read before deeper
   interface or historical material.
2. Perform a focused, read-only calibration review of the overnight-load P50
   before changing any live model parameter.
3. Keep paired carry and EV reserve recovery isolated until their documented
   design/evidence gates pass.
