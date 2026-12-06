# Session Log - Brain4 Recent Export-for-Cash Window Audit

- Timestamp: 2026-07-01 17:30:38 AEST
- Scope: Audit recent Brain4 logs and live sell-gate sensors to determine whether any recent export-for-cash windows would have made sense under the current live model
- Outcome: PASS

## Summary

This audit checked the running Brain4 model on the HA host, not a stale local copy.

The following evidence sources were used:

- Live Brain4 decision template in `/config/packages/brain4_shadow.yaml`
- Recent Brain4 CSV logs in `/config/brain4_logs/brain4_2026-06-20.csv` through `/config/brain4_logs/brain4_2026-06-30.csv`
- Current live HA states via Supervisor API for sell thresholds and gating sensors

## Current Live Model Criteria for Battery Export

The current live Brain4 model only enters battery-export mode (`Force Discharge`) when one of these applies:

1. `spike` sell event with:
   - SoC above sell floor
   - battery sell allowed
   - cost basis valid
   - replacement risk acceptable
   - current sell price at or above required profitable sell price

2. `sell_now >= sell_hard`
   - plus the same gating conditions above

3. Ranked sell window (`in_sell_window = true`)
   - plus the same gating conditions above
   - plus `sell_now >= required_profitable_sell_price`

This means high export price alone is not enough. The model also requires profitability and risk approval.

## Recent Realized Window Audit

Reviewed log range:

- 2026-06-20 through 2026-06-30 inclusive

Findings from the recent logs:

- Total recent `Force Discharge` windows found: `0`
- Total recent `SPIKE_SELL` windows found: `0`
- Total recent `HARD_SELL` windows found: `0`
- Total recent `RANKED_SELL` windows found: `0`

Recent daily max export prices observed:

- 2026-06-20: `0.10`
- 2026-06-21: `0.13`
- 2026-06-22: `0.16`
- 2026-06-23: `0.19`
- 2026-06-24: `0.25`
- 2026-06-25: `0.18`
- 2026-06-26: `0.24`
- 2026-06-27: `0.14`
- 2026-06-28: `0.11`
- 2026-06-29: `0.13`
- 2026-06-30: `0.19`

## Live Sell Gates at Audit Time

- `input_number.brain4_sell_hard_limit`: `0.35`
- `sensor.brain4_required_profitable_sell_price`: `0.3141`
- `sensor.brain4_expected_replacement_price`: `0.315`
- `sensor.brain4_sell_floor_soc`: `35`
- `input_boolean.brain4_battery_sell_allowed`: `on`
- `sensor.brain4_replacement_risk_acceptable`: `False`
- `sensor.brain4_ranked_sell_window.best_sell_price`: `0.36`

## Interpretation

### Looking backward at recent realized windows

No recent realized window in the checked logs met the current live export economics.

Reason:

- The best realized sell prices over 20-30 June topped out at `0.25`, which is below both:
  - the hard sell threshold of `0.35`
  - the current required profitable sell price of `0.3141`

So, under the current live model, there were **no recent realized windows where battery export for cash would have made sense**.

### Looking at the live forward-looking sell ranking

At audit time, the ranked sell helper reports:

- `2 slots`
- `best_sell_price = 0.36`

That suggests there may be forecast sell windows that are economically interesting on price alone.

However, the current live model still would **not** export battery energy at this moment because:

- `sensor.brain4_replacement_risk_acceptable = False`

That live risk gate blocks `Force Discharge` even if price clears the profitable threshold.

## Conclusion

Under the **current live Brain4 model**:

1. There were no recent realized export-for-cash windows in the reviewed logs from 2026-06-20 to 2026-06-30.
2. The market did not recently clear the live profitable-sell threshold.
3. There may be forecast high-price slots now or soon, but the current live risk gate would still block battery export until `replacement_risk_acceptable` turns `True`.

## Files Touched

- Local mirror: `docs/session_logs/_mirror_from_ha/20260701_173038_aest__session_log__brain4_recent_export_cash_window_audit.md`
- Remote session log target: `/config/docs/session_logs/20260701_173038_aest__session_log__brain4_recent_export_cash_window_audit.md`

## Validation

- Live decision logic confirmed from `/config/packages/brain4_shadow.yaml`
- Recent logs queried directly from `/config/brain4_logs` on HA host
- Live thresholds and gate states queried directly from HA Supervisor API
