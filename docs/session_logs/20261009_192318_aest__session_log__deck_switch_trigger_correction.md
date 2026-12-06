# Deck-switch trigger correction — session log

- **Timestamp:** 2026-10-09 19:23:18 AEST
- **AI-WRITE-SYNC:** `opal-circuit-fern-4826`
- **Host/context:** Home Assistant workspace; Work Item 423.
- **Scope:** Correct the outdoor-light trigger after live history showed the kitchen-bench input is stale.

## Evidence and action

- `binary_sensor.kitchen_benchlight_input` and `switch.kitchen_benchlight` have not changed since 5 October; the kitchen automation last triggered 3 October.
- The user's physical test fired `automation.deck_light_switch_toggle` at 19:20:16 AEST.
- Moved the hold plus Cornford on/off actions from the stale kitchen automation to that proven physical deck-switch automation.

## Files touched

- Local: `config/automations.yaml`
- Local and intended remote mirror: this session log.

## Validation

- Ruby YAML parse: PASS.
- `git diff --check`: PASS.
- Home Assistant `check_config --config /config`: PASS after deployment.
- Automation reload: PASS; `automation.deck_light_switch_toggle` is enabled.

## Outcome

**PASS** — Corrected configuration is deployed and the session log is mirrored to live `/config`. No lights were operated by this correction.

## Next actions

1. Confirm the next physical ON edge turns on and holds Cornford, and the OFF edge turns it off and releases the hold.
