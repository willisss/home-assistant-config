# Session Log - FoxESS Export Curtailment on Negative Price (functional)

- Host: SSH `ha`, HA REST API. Scope: make solar curtailment work (user's
  prior attempts failed), and answer whether an HA MCP server is usable.

## MCP question
No Home Assistant connector is installed in this Claude session
(list_connectors returned none). The HA "MCP Server" integration exposes the
Assist/intent API and is not wired to this client; even if it were, it is far
less capable than the SSH + REST + recorder-DB access used all session. No
change made; SSH/REST remains the right tool here.

## Why the previous attempt failed
`amber_foxess_export_guard.yaml.disabled` (from the initial repo import) used
raw `modbus.write_register` to a GUESSED address (51803, commented "MAY NEED
ADJUSTMENT") with a hardcoded hub name — almost certainly the wrong register
for this inverter, so it never took effect.

## Correct control (verified live)
The foxess_modbus integration exposes `number.fox_export_power_limit`
(0-99999 W). Setting it to 0 caps grid feed-in, forcing PV curtailment when
the battery is full. Verified on this inverter 2026-07-16: commanded 800 W ->
read-back `sensor.fox_export_power_limit` = 800; restored to 30000 (readback
30000). This bidirectional read-back is exactly what the raw-register approach
could not achieve.

## Guard deployed: config/packages/foxess_export_curtailment.yaml
- Helpers: input_boolean.foxess_export_curtail_enabled (on),
  input_number.foxess_curtail_price_threshold (0.0),
  foxess_curtail_hysteresis (0.005), foxess_export_limit_normal_w (30000).
- binary_sensor.foxess_export_curtail_active (diagnostic, with readback attr).
- Automation "FoxESS - export curtailment on negative price": on feed-in price
  change / enable toggle / 5-min / HA start, clamps export limit to 0 when
  price <= threshold-band and restores to normal when price >= threshold+band
  (hysteresis dead-band avoids flapping near 0). Only writes on change. FAIL-
  SAFE: guard disabled or price sensor unavailable -> restore normal export
  (never left stuck curtailed). Orthogonal to Brain4 (export cap independent
  of work mode; Brain4 never sells at negative price so no conflict).

## Validation (live)
- check_config valid; reloads clean.
- Inactive at +3c (limit 30000, curtail_active off) — correct.
- Forced-curtail test (threshold raised to 0.05 > 3c): export limit -> 0,
  readback 0, curtail_active on. Restore (threshold 0.0): -> 30000, readback
  30000, curtail_active off. Full cycle proven. Threshold left at 0.0, enabled.

## Context: negative feed-in is sporadic/mild
Recorder last 7d: 0-5 negative 30-min intervals/day, most-negative ~ -1c. So
current dollar impact is small, but the guard protects against worse solar
days and stops paying to export.

## Outcome
PASS — curtailment functional and verified on the real inverter.
