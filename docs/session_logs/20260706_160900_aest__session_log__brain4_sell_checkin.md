# Session Log - Brain4 Sell Check-in

- Timestamp: 2026-07-06 16:09:00 AEST
- Scope: Live check-in on whether Brain4 has been selling/exporting recently, using current HA state, recent Brain4 CSV logs, and Fox feed-in energy history.
- Outcome: PASS

## Summary

Current live state says Brain4 is **not selling right now**:

- `sensor.brain4_decision = Self Use`
- `sensor.brain4_effective_desired_mode = Self Use`
- `sensor.brain4_export_price = 0.08`
- `sensor.brain4_required_profitable_sell_price = 0.1891`
- `sensor.fox_feed_in = 0`
- `sensor.fox_feed_in_energy_today = 0.5 kWh`

Recent Brain4 logs (`2026-07-01` through `2026-07-05`) show that Brain4 did enter `Feed-in First` on several days:

- `2026-07-01`: 17 rows
- `2026-07-03`: 29 rows
- `2026-07-04`: 39 rows
- `2026-07-05`: 12 rows

However, the sampled `Feed-in First` rows all carried `reason = AUTO_FEED-IN_FIRST` with `shadow_reason` values like:

- `SOLAR_SPILL spare_w=2525 soc=95 sell=0.07 bridge=SURPLUS`
- `SOLAR_SPILL spare_w=2146 soc=99 sell=0.02 bridge=SURPLUS`
- `SOLAR_SPILL spare_w=2916 soc=95 sell=-0.0 bridge=SURPLUS`

This indicates the observed export behavior is spill-style export with the battery already very full, not intentional profitable battery arbitrage.

## Export Energy History

Daily max values from `sensor.fox_feed_in_energy_today` history:

- `2026-07-01`: `1.6 kWh`
- `2026-07-02`: `0.0 kWh`
- `2026-07-03`: `1.5 kWh`
- `2026-07-04`: `5.2 kWh`
- `2026-07-05`: `0.6 kWh`
- `2026-07-06`: `0.5 kWh` so far

So there **has** been actual export energy, especially on `2026-07-04`, but the Brain4 decision traces attribute it to `SOLAR_SPILL` windows rather than cash-motivated battery export.

## Current Sell Context

Current live sell-related entities:

- `input_number.brain4_sell_hard_limit = 0.35`
- `sensor.brain4_ranked_sell_window.best_sell_price = 0.13`
- `sensor.brain4_ranked_sell_window.in_sell_window = false`
- `sensor.brain4_sell_floor_soc = 55`
- `sensor.brain4_fast_soc_pct = 91.6`
- `sensor.brain4_export_price = 0.08`
- `sensor.brain4_required_profitable_sell_price = 0.1891`
- `sensor.brain4_expected_replacement_price = 0.25`

These confirm that, at the time of inspection, the live market/export conditions were still below the current profitable-sell bar.

## Conclusion

Yes, there has been some recent export, but it still looks like **solar spill export**, not **battery export for cash**.

The strongest evidence is:

1. live mode is currently `Self Use`
2. current export price (`0.08`) is well below the required profitable sell price (`0.1891`)
3. ranked sell window currently shows `0 slots`
4. sampled `Feed-in First` rows all point to `SOLAR_SPILL` reasons at very high SoC

## Files / Data Read

- `/config/brain4_logs/brain4_2026-07-01.csv` through `/config/brain4_logs/brain4_2026-07-05.csv`
- HA live states via Supervisor API
- HA history for `sensor.fox_feed_in_energy_today`
