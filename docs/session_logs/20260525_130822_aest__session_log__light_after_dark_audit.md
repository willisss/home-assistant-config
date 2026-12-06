# Session Log

- Timestamp (AEST): 2026-05-25 13:08:22 AEST
- Host/context: Local workspace `/Users/rich/Documents/New project`; live Home Assistant audit via `ssh ha`
- Scope: Save/commit workspace baseline, rerun sync checklist, then audit after-dark light behavior including switch-backed lights.

## Actions performed
- Added canonical session protocol docs to this workspace and updated `README.md` links so the sync checklist can run here.
- Updated `.gitignore` to ignore temporary live-package YAML files.
- Created the first baseline git commit for this workspace: `66fa959 chore: save workspace baseline`.
- Re-ran sync checklist sections A-E successfully.
- Inventoried live `light.*` entities and likely light-bearing `switch.*` entities from HA registries.
- Mapped anonymous Hue and switch-backed light entities back to device names where possible.
- Inspected live automations governing after-dark lighting behavior, including outdoor motion lights, TV-room scene lights, sunset routines, utility lights, occupancy simulation, and night-arm logic.

## Files touched
- Remote:
  - `/config/docs/session_logs/20260525_130822_aest__session_log__light_after_dark_audit.md`
- Local:
  - `.gitignore`
  - `README.md`
  - `docs/SESSION_LOG_PROTOCOL.md`
  - `docs/SESSION_SYNC_CHECKLIST.md`
  - `docs/brain_v4/CURRENT_STATE.md`
  - `docs/brain_v4/OPERATING_RUNBOOK.md`
  - `docs/brain_v4/REMOTE_ACTIVITY_LOG_PROTOCOL.md`
  - `brain-handoff.md`

## Validation evidence
- Repo sync after commit:
  - `git rev-parse HEAD` -> `66fa9591e5d1abe0fcc518799ef6e7cbea8e172b`
  - `git status --short` -> clean
- Remote log path check passed and latest session logs listed successfully.
- Brain4 baseline spot-check passed:
  - `sensor.brain4_data_fresh = True`
  - `sensor.brain4_decision = Force Charge`
  - `sensor.brain4_reason = BUY_SHADOW bridge=SHORT gap=8.74 buy=0.12`
  - `sensor.brain4_agrees_with_v2 = False`
  - `automation.arbitrage_brain_v2_apply_foxess_mode = on`
  - `input_boolean.brain4_shadow_mode = on`
  - `input_boolean.brain4_controller_armed = off`
- Lighting audit highlights from live config:
  - TV-room side lights are `light.tvroom.left` and `light.tvroom.right` (Hue Play bars).
  - Switch-backed evening/outdoor lights include `switch.cornford_gate_light`, `switch.driveway_floodlight`, `switch.frontdoor_light`, `switch.christmastree`, `switch.garage_ceilinglight`, `switch.garage_benchlight`, and `switch.0xa4c138ec66651cd3` (`laundry_door_light`).
  - `Deck Light Switch - toggle` OFF branch has `switch.turn_off` with no explicit target entity.
  - `Laundry Door Opens - Turn on laundry door light` is daytime-only (`30m after sunrise` to `30m before sunset`), so it will not auto-light after dark.

## Outcome
- PASS_WITH_NOTES

## Next actions
- If desired, patch the `Deck Light Switch - toggle` automation so the OFF branch explicitly targets `switch.deck_lights`.
- If the laundry light is expected to help after dark, review that automation's sun condition because it currently excludes nighttime operation.
- For a stronger behavioral verification, run a second pass tonight using actual state/trace history after sunset.
