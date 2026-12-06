# Session Log - Brain4 Profitable Sell Formula Trace

- Timestamp: 2026-07-01 19:17:00 AEST
- Scope: Trace the live Brain4 profitable-sell threshold to explain why the running model is not treating 20c as an acceptable battery-export price
- Outcome: PASS

## Summary

This was a read-only audit against the live Home Assistant model.

The goal was to explain the current `sensor.brain4_required_profitable_sell_price` value and confirm whether the running model is intentionally more conservative than a simple 20c export policy.

## Live Findings

Current live states at audit time:

- `sensor.brain4_cost_basis_per_kwh = 0.25`
- `input_number.brain4_round_trip_efficiency = 0.88`
- `input_number.brain4_min_profitable_spread = 0.03`
- `input_number.brain4_battery_friction_aud_per_kwh = 0.0`
- `sensor.brain4_required_profitable_sell_price = 0.3141`
- `sensor.brain4_expected_replacement_price = 0.34`
- `input_boolean.brain4_cost_basis_valid = on`
- `sensor.brain4_replacement_risk_acceptable = False`

## Formula Trace

The live running threshold is explained by:

- effective sell break-even = `cost_basis / round_trip_efficiency`
- required profitable sell price = `effective break-even + min profitable spread`

Using the current live values:

- `0.25 / 0.88 = 0.2841`
- `0.2841 + 0.03 = 0.3141`

So the current profitable-sell threshold of `31.41c` is mathematically consistent with the running model.

## Interpretation

This means the current live model is not using 20c as a battery-export floor.

Instead, it is requiring the sell price to beat:

1. the current stored-energy cost basis (`25c`)
2. round-trip battery losses (`88%` efficiency)
3. the configured minimum profitable spread (`3c`)

That combination pushes the live battery-export threshold up to `31.41c`.

## Recent Market Comparison

Recent Brain4 logs reviewed:

- `/config/brain4_logs/brain4_2026-06-20.csv` through `/config/brain4_logs/brain4_2026-06-30.csv`

Results:

- Days sampled: `11`
- Rows sampled: `3412`
- Maximum realized sell price: `0.25`
- Count of intervals with sell price `>= 0.20`: `23`
- Count of intervals with sell price `>= 0.25`: `2`
- Count of intervals with sell price `>= 0.30`: `0`
- Count of intervals with sell price `>= 0.3141`: `0`

## Conclusion

The reason the running model is not treating 20c as a valid export price is:

- not a bug in the live arithmetic
- but the fact that the live profitability model is based on stored-energy cost basis plus losses plus spread

Under the current live model:

- `20c` may feel like a reasonable policy target
- but it is below the mathematically required profitable sell threshold
- therefore the model will not battery-export at that price

## Practical Takeaway

If the desired policy is truly “battery export can be okay from around 20c,” then one of these assumptions would need to change:

1. lower the effective stored-energy cost basis used for sell decisions
2. reduce the required profit spread
3. change the sell policy from strict cost-basis profitability to a softer strategic export floor
4. split “economic optimum” from “acceptable discretionary export” into separate gates

## Files Touched

- Local mirror: `docs/session_logs/_mirror_from_ha/20260701_191700_aest__session_log__brain4_profitable_sell_formula_trace.md`
- Remote session log target: `/config/docs/session_logs/20260701_191700_aest__session_log__brain4_profitable_sell_formula_trace.md`

## Validation

- Live pricing inputs read from HA Supervisor API
- Live decision logic inspected in `/config/packages/brain4_shadow.yaml`
- Recent price-history frequency checked directly from HA-host Brain4 CSV logs
