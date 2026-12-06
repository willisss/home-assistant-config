# Session Log - Brain4 Anchor Basis Soften Deploy

- Timestamp: 2026-07-01 20:49:00 AEST
- Scope: Deploy a live Brain4 economics change so the cost-basis re-anchor seeds from the cheaper of the recent 24h import average and the 7-day import average, then validate and restart Home Assistant
- Outcome: PASS

## Change Summary

Modified the live Brain4 economics package:

- Remote file: `/config/packages/brain4_economics.yaml`

Changed only the `default_basis` calculation inside the cost-basis maintenance automation.

### Previous behavior

When available, Brain4 always preferred the recent rolling import average:

- `sensor.brain4_import_price_avg`

and only fell back to the 7-day average if that recent value was unavailable.

### New behavior

When both are available, Brain4 now seeds re-anchors from:

- `min(sensor.brain4_import_price_avg, sensor.electricity_price_avg_7_days)`

Fallback order remains:

1. cheaper of recent 24h average and 7-day average
2. recent 24h average only
3. 7-day average only
4. current import price
5. configured buy limit

## Why This Change

The live Brain4 ledger was functioning correctly, but it was anchoring to a relatively hot recent import average and therefore preserving a conservative battery-export threshold.

This patch keeps the rolling ledger intact while softening the anchor bias.

## Files Touched

### Local

- `/private/tmp/brain4_economics.yaml` (temporary working copy)
- `docs/session_logs/_mirror_from_ha/20260701_204900_aest__session_log__brain4_anchor_basis_soften_deploy.md`

### Remote

- `/config/packages/brain4_economics.yaml` (modified)
- `/config/packages/_archive/brain4_economics.yaml.pre_anchor_soften_20260701_2044` (backup)
- `/config/docs/session_logs/20260701_204900_aest__session_log__brain4_anchor_basis_soften_deploy.md` (session log)

## Validation Steps

1. Pulled the live package into a local working copy.
2. Patched only the `default_basis` block.
3. Backed up the live package before deployment.
4. Pushed the modified package back to HA.
5. Ran HA full config validation:
   - `sudo docker exec homeassistant python -m homeassistant --script check_config -c /config`
   - result: passed
6. Restarted Home Assistant.
7. Verified the economics automation and sensors after restart.

## Before / After

### Before deploy

- `sensor.brain4_cost_basis_per_kwh = 0.2508`
- `sensor.brain4_required_profitable_sell_price = 0.315`
- `sensor.brain4_import_price_avg = 0.28`
- `sensor.electricity_price_avg_7_days = 0.2171`

### After restart and first live update

- `sensor.brain4_cost_basis_per_kwh = 0.18`
- `sensor.brain4_required_profitable_sell_price = 0.2345`
- `sensor.brain4_import_price_avg = 0.18`
- `sensor.electricity_price_avg_7_days = 0.2167`
- `input_datetime.brain4_last_cost_basis_update = 2026-07-01 20:48:21`
- `automation.brain4_maintain_battery_cost_basis = on`

## Interpretation

The deployment succeeded and Brain4 immediately re-anchored to a materially lower basis.

Most important effect:

- required profitable sell price fell from roughly `31.5c` to `23.45c`

That is a substantial shift and should make the system much more willing to recognize export-worthy conditions over the next few days without abandoning the rolling cost ledger.

## Monitoring Plan

Observe for the next few days:

1. `sensor.brain4_cost_basis_per_kwh`
2. `sensor.brain4_required_profitable_sell_price`
3. `sensor.brain4_replacement_risk_acceptable`
4. `sensor.brain4_decision`
5. any `Force Discharge`, `RANKED_SELL`, or `SELL_BLOCKED_UNPROFITABLE` reasons in Brain4 logs

## Notes

- This change intentionally did **not** alter:
  - round-trip efficiency
  - profitable spread
  - replacement-risk logic
  - sell-floor logic
- That makes the next few days a clean read on anchor-policy impact alone.
