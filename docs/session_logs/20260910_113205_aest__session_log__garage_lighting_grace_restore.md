# Session Log — Garage Lighting Grace-Period Restore

**Timestamp (AEST):** 2026-09-10 11:32:05 AEST
**AI-WRITE-SYNC:** `ember-circuit-harbor-4827`

## Context and scope

- Local workspace: `/Users/rich/HomeAssistant`
- Live Home Assistant configuration: `/config`
- Lane: production repair
- Owner: `PM Mirror - Garage` remains the sole automation writer for the ceiling,
  bench, and bikes garage-light circuits.

## Problem

The active garage proposal changed directly from `ON` to `OFF_QUIET` whenever
fused garage presence cleared. Recorder history showed the three light circuits
being turned off within about 74 ms of that transition. This regressed the
configured five-minute normal clear window; the hard cap was still correctly
configured for 30 minutes.

## Actions performed

1. Read the live state, last-day history, active package, previous lighting
   session log, and the relevant automation path without operating a device.
2. Restored the configurable `garage_quiet_minutes` window (default five
   minutes) and the three-minute traced-out window in the garage proposed-state
   and countdown templates.
3. Kept the current active-person fusion, door-event pulse, three-circuit
   mirror ownership, and 30-minute hard-cap lockout intact.
4. Applied only exact, pre-validated matching blocks to the live package. An
   on-host backup was created at
   `/config/packages/presence_model.yaml.ai_20260910_112802`.
5. Reloaded only `template`, `automation`, and `input_number` configuration
   domains after validation. No Core restart and no direct light service call
   occurred.

## Files touched

- Local: `config/packages/presence_model.yaml`
- Local: this session log
- Live: `/config/packages/presence_model.yaml`
- Live: `/config/docs/session_logs/20260910_113205_aest__session_log__garage_lighting_grace_restore.md`
- Live backup: `/config/packages/presence_model.yaml.ai_20260910_112802`

The local and live package hashes already differed before this repair and remain
different. The live edit was exact-match and targeted only the four timeout
regression blocks; no other live or pre-existing workspace changes were copied
or overwritten.

## Validation evidence

- Local YAML parse: PASS.
- `hass --script check_config -c /config`: exit 0.
- `template.reload`, `automation.reload`, and `input_number.reload`: HTTP 200.
- Immediately after reload, with garage presence `off`, the live proposed state
  was `ON_QUIET_WINDOW` and the countdown started at `5.0` minutes, then fell to
  `4.7` minutes. This confirms that a clear event is now held rather than
  immediately commanding off.
- The ceiling, bench, and bikes circuits remained `off` throughout deployment
  and verification.
- No matching recent Home Assistant template or automation errors were found.

## Outcome

**PASS.** Garage lights will now stay on for five minutes after ordinary fused
presence clears, or three minutes after a traced garage-to-outside departure.
The independent 30-minute hard cap and manual hold behaviour are unchanged.

## Next actions

Observe the next normal garage visit to confirm the expected five-minute hold in
ordinary use. The on-host backup may be retained until that observation is
complete.
