# Session Log - Brain4 Cost Basis Effectiveness Trace

- Timestamp: 2026-07-01 20:40:00 AEST
- Scope: Trace the live Brain4 cost-basis path in order of effectiveness, confirm whether the 25c basis is stale or actively maintained, and identify the highest-leverage next change
- Outcome: PASS_WITH_NOTES

## Summary

The live Brain4 cost basis is **not** sourced from the older `solar_brain_*` helpers.

Active source of truth:

- `/config/packages/brain4_economics.yaml`
- template sensors:
  - `sensor.brain4_cost_basis_per_kwh`
  - `sensor.brain4_required_profitable_sell_price`
  - `sensor.brain4_expected_replacement_price`
- automation:
  - `automation.brain4_maintain_battery_cost_basis`

## Key Finding

The current Brain4 cost basis is a dedicated rolling ledger:

- `input_number.brain4_stored_cost_total = 8.337`
- `input_number.brain4_costed_energy_kwh = 33.204`
- therefore:
  - `8.337 / 33.204 = 0.2508`
  - matching live `sensor.brain4_cost_basis_per_kwh = 0.2508`

This means the 25c value is not an arbitrary constant and not a stale leftover from the retired solar-brain ledger.

## Live Formula Path

From `/config/packages/brain4_economics.yaml`:

1. `Brain4 Cost Basis Per kWh`
   - `stored_cost_total / costed_energy_kwh`

2. `Brain4 Effective Sell Break Even`
   - `(cost_basis / round_trip_efficiency) + friction`

3. `Brain4 Required Profitable Sell Price`
   - `effective_sell_break_even + min_profitable_spread`

Using current live values:

- `cost_basis = 0.2508`
- `round_trip_efficiency = 0.88`
- `friction = 0.0`
- `min_profitable_spread = 0.03`

Result:

- effective break-even `= 0.2508 / 0.88 = 0.2850`
- required profitable sell `= 0.2850 + 0.03 = 0.315`

Matching live sensor:

- `sensor.brain4_required_profitable_sell_price = 0.315`

## How the Ledger Is Maintained

The cost-basis automation runs on:

- HA start
- every 5 minutes
- `sensor.fox_battery_charge_total` changes
- `sensor.fox_battery_discharge_total` changes

It maintains:

- running stored cost total
- running costed energy kWh
- rolling basis for discharge removal

Per-step logic:

- added cost
  - grid-charged share of charge delta × current import price
  - solar-charged share of charge delta × current export price
- removed cost
  - discharge delta × current basis

## Is It Stale?

No. It is active and rolling.

Recent history on 2026-07-01 shows both helpers changing repeatedly:

- `input_number.brain4_stored_cost_total`
  - `8.201 -> 8.235 -> 8.269 -> 8.303 -> 8.337`
- `input_number.brain4_costed_energy_kwh`
  - `32.804 -> 32.904 -> 33.004 -> 33.104 -> 33.204`

The automation is on and recently triggered:

- `automation.brain4_maintain_battery_cost_basis = on`
- `last_triggered = 2026-07-01T10:37:06.345415+00:00`
- `input_datetime.brain4_last_cost_basis_update = 2026-07-01 20:37:06`

## Why the Basis Is Still High

Two live factors are keeping the basis elevated:

1. **High anchor/default basis**
   - Anchor default basis prefers:
     - `sensor.brain4_import_price_avg`
     - then `sensor.electricity_price_avg_7_days`
     - then current import price
     - then buy limit
   - Current values:
     - `sensor.brain4_import_price_avg = 0.28`
     - `sensor.electricity_price_avg_7_days = 0.2171`
     - `sensor.amber_general_price = 0.34`
   - So if the ledger anchors, it will tend to seed around a relatively high recent import average.

2. **Recent charging is expensive**
   - The latest rolling changes indicate the battery has been taking on energy at high import prices.
   - Recent cost delta example:
     - cost total rose by `0.136`
     - costed energy rose by `0.400`
     - implied incremental charge cost about `34c/kWh`

This means the current 25c basis is not irrational; it is being reinforced by expensive recent refill conditions.

## Comparison With Old Solar-Brain Ledger

The older solar-brain helpers remain present but are not the active Brain4 source:

- `sensor.solar_brain_battery_cost_basis_per_kwh = 0.169`
- `sensor.solar_brain_required_profitable_sell_price = 0.292`

Brain4 is using a separate, newer ledger:

- `sensor.brain4_cost_basis_per_kwh = 0.2508`
- `sensor.brain4_required_profitable_sell_price = 0.315`

## Effectiveness Ranking

Based on live evidence, the highest-leverage order remains:

1. **Cost basis model**
   - biggest direct impact on export threshold
2. **Replacement risk gate**
   - hard blocker even when price is good
3. **Minimum profitable spread**
   - moderate impact
4. **Round-trip efficiency assumption**
   - smaller impact

## Practical Conclusion

The cost basis is the strongest lever, but not because it is stale or broken.

It is strong because:

- it is working as designed
- it is seeded by fairly high recent import averages
- it is currently being refreshed with expensive charging energy

So the most effective next change is **not** “fix a broken 25c bug.”

The most effective next change is to decide whether the current Brain4 cost-basis policy is too conservative for your operating intent:

- keep strict rolling replacement economics, or
- soften the anchor / decay / valuation method so the battery is allowed to sell sooner

## Files Touched

- Local mirror: `docs/session_logs/_mirror_from_ha/20260701_204000_aest__session_log__brain4_cost_basis_effectiveness_trace.md`
- Remote session log target: `/config/docs/session_logs/20260701_204000_aest__session_log__brain4_cost_basis_effectiveness_trace.md`

## Validation

- Live package traced in `/config/packages/brain4_economics.yaml`
- Live helper states read via HA Supervisor API
- Live helper history read from HA history API
- Live automation status confirmed on HA host
