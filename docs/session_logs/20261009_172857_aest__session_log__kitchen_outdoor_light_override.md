# Kitchen outdoor-light override — session log

- **Timestamp:** 2026-10-09 17:28:57 AEST
- **AI-WRITE-SYNC:** `copper-orbit-lantern-7352`
- **Host/context:** Home Assistant workspace; Work Item 423, `work-item/423-kitchen-outdoor-light-override`
- **Scope:** Make the kitchen bench physical rocker a persistent manual on/off control for deck and Cornford gate lights, without changing their normal automatic behaviour after release.

## Baseline and actions

- Compared the live `/config/automations.yaml` with the repository. The relevant kitchen, deck, and Cornford rules matched; unrelated local garage/alarm changes were preserved.
- Confirmed live entities: `binary_sensor.kitchen_benchlight_input`, `switch.deck_lights`, and `switch.cornford_gate_light`.
- Created Work Item 423: **Lighting: kitchen switch manual override for deck and Cornford gate**.
- Added a restart-restored `input_boolean.kitchen_outdoor_lights_hold` helper.
- Each kitchen-switch edge now toggles the helper plus both outdoor lights. The held state is independent of the existing deck-only override.
- Made deck presence logic treat the new helper as a hold, and made both Cornford auto-off paths yield while it is set.

## Files touched

- Local: `config/automations.yaml`
- Local: `config/packages/presence_model.yaml`
- Local and intended remote mirror: this session log at `/config/docs/session_logs/20261009_172857_aest__session_log__kitchen_outdoor_light_override.md`

## Validation evidence

- Ruby YAML parser: PASS for both changed YAML files.
- `git diff --check`: PASS.
- Live Home Assistant Core container has PyYAML 6.0.3 available for the deployment-time check.
- Home Assistant `check_config --config /config`: PASS after deployment.
- Reloaded only `input_boolean`, `template`, and `automation` domains: PASS.
- Post-reload availability: `input_boolean.kitchen_outdoor_lights_hold=off`; Kitchen bench light, Cornford Gate Light, and Cornford Light - automatic turn off automations are all `on`.
- No direct light/switch service calls or physical-light tests were performed.

## Outcome

**PASS** — The reconciled production change is deployed, validated, and the session log is mirrored to live `/config`.

## Next actions

1. Test the two kitchen-switch edges naturally: first click should hold both outdoor lights on; second click should turn both off and release the hold.
2. If a rollback is required, remove `input_boolean.kitchen_outdoor_lights_hold` and its references from the two configured files, reload the same three domains, and retain this session log.
