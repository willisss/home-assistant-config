# Session Log - Brain4 Recent Sell Window Audit

- Timestamp: 2026-07-08 10:30:36 AEST
- Scope: Determine whether there were any recent windows where the system should have been able to sell, using the current live Brain4 model and a softer-threshold counterfactual.
- Outcome: PASS

## Current Live Model Snapshot

Current live Brain4 sell state at audit time:

- `sensor.brain4_export_price = 0.03`
- `sensor.brain4_required_profitable_sell_price = 0.204`
- `sensor.brain4_expected_replacement_price = 0.0333`
- `input_number.brain4_sell_hard_limit = 0.35`
- `sensor.brain4_ranked_sell_window.best_sell_price = 0.15`
- `sensor.brain4_ranked_sell_window.in_sell_window = false`
- `sensor.brain4_sell_floor_soc = 35`
- `sensor.brain4_fast_soc_pct = 96.1`
- `sensor.brain4_decision = Self Use`
- `sensor.brain4_effective_desired_mode = Self Use`

## Recent-Window Result Under The Current Live Model

Live HA history was evaluated from `2026-07-01 00:00 AEST` to `2026-07-08 10:45 AEST`.

A sell window was considered a genuine candidate only when:

1. `brain4_export_price >= brain4_required_profitable_sell_price`, and
2. `brain4_fast_soc_pct >= brain4_sell_floor_soc`

Result:

- candidate windows: `0`
- hard-limit (`>= 0.35`) windows: `0`

Daily maxima versus the live profitable-sell bar:

- `2026-07-01`: max export price `0.12`, best gap vs required `-0.244`
- `2026-07-02`: max export price `0.14`, best gap vs required `-0.189`
- `2026-07-03`: max export price `0.11`, best gap vs required `-0.223`
- `2026-07-04`: max export price `0.11`, best gap vs required `-0.211`
- `2026-07-05`: max export price `0.10`, best gap vs required `-0.179`
- `2026-07-06`: max export price `0.11`, best gap vs required `-0.149`
- `2026-07-07`: max export price `0.15`, best gap vs required `-0.205`
- `2026-07-08`: max export price `0.19`, best gap vs required `-0.206`

Conclusion under the *current live model*: there were **no real missed sell windows** in the last week.

## Why The Live Bar Is High

Live profitability components read at audit time:

- `sensor.brain4_effective_sell_break_even = 0.174`
- `sensor.brain4_required_profitable_sell_price = 0.204`
- `input_number.solar_brain_replacement_margin = 0.05`
- `input_number.brain4_round_trip_efficiency = 0.88`
- `input_boolean.solar_brain_cost_basis_valid = on`
- `input_number.solar_brain_battery_stored_cost_total = 2.08`
- `input_number.solar_brain_battery_costed_energy_kwh = 12.283`

This confirms the live model is still anchored to stored-energy cost basis plus losses and margin, not simply to a strategic export floor.

## Counterfactual: Softer Thresholds

If the export policy were softened while keeping `SoC >= 35%`:

### At `>= 0.15 $/kWh`

- total candidate time: `0.23 h`
- windows: `4`
- observed windows:
  - `2026-07-07 07:15 -> 07:20` (`5 min`, SoC `83.1`, max price `0.15`)
  - `2026-07-08 07:10 -> 07:11` (`1 min`, SoC `85.1`, max price `0.19`)
  - `2026-07-08 07:16 -> 07:20` (`4 min`, SoC `85.1`, max price `0.15`)
  - `2026-07-08 07:26 -> 07:30` (`4 min`, SoC `85.9`, max price `0.15`)

### At `>= 0.18 $/kWh`

- total candidate time: `0.02 h`
- windows: `1`
- observed window:
  - `2026-07-08 07:10 -> 07:11` (`1 min`, SoC `85.1`, max price `0.19`)

### At `>= 0.20 $/kWh`

- windows: `0`

## Interpretation

If the intended policy is “make appropriate sales when the market is decent,” then the last week still did **not** contain broad, obvious sell opportunities.

What it *did* contain was:

- no windows that satisfied the current strict profitability model,
- a few **very short** windows around `15c`, and
- one **tiny** `19c` spike around `2026-07-08 07:10 AEST`.

So the main story is:

1. the current live model is conservative enough that it blocked all recent sales, and
2. even a softer sell policy would only have captured a handful of brief windows, not sustained arbitrage opportunities.

## Files / Data Read

- Live HA states via Supervisor API
- Live HA history for:
  - `sensor.brain4_export_price`
  - `sensor.brain4_required_profitable_sell_price`
  - `sensor.brain4_fast_soc_pct`
  - `sensor.brain4_effective_desired_mode`
  - `sensor.fox_feed_in`
  - `sensor.fox_feed_in_energy_today`
  - `sensor.brain4_decision`
- Brain4 CSV logs:
  - `/config/brain4_logs/brain4_2026-07-01.csv` through `/config/brain4_logs/brain4_2026-07-07.csv`
