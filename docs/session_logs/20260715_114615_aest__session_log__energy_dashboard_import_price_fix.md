# Session Log - Energy Dashboard Import Price Mapping Fix

- Timestamp: 2026-07-15 11:46:15 AEST
- Host/context: Local Mac (Claude Code), HA websocket API (long-lived token) direct to 192.168.1.9:8123; SSH for verification.
- Scope: Fix the Energy Dashboard grid-source import price entity, which was mapped to `sensor.amber_feed_in_price` (the export price) instead of `sensor.amber_general_price` — flagged in the 2026-07-14 arbitrage assessment (energy-arbitrage-analysis.md finding: "Incorrect Energy Dashboard import price"). This invalidated all Energy Dashboard import-cost figures.

## Change

Via websocket `energy/get_prefs` → modify → `energy/save_prefs` (the supported
runtime path; `.storage/energy` was not hand-edited):

- grid source `entity_energy_price`:
  `sensor.amber_feed_in_price` → `sensor.amber_general_price`
- `entity_energy_price_export` unchanged (`sensor.amber_feed_in_price`, correct).

## Validation

- `energy/get_prefs` round-trip after save confirms:
  import = `sensor.amber_general_price`, export = `sensor.amber_feed_in_price`.
- `.storage/energy` persistence confirmed after HA's debounced store write.

## Notes

- This fix is forward-looking only: historical Energy Dashboard cost data
  computed with the wrong price remains wrong in recorder statistics
  (`sensor.fox_grid_consumption_energy_today_cost` history before
  2026-07-15 ~11:45 AEST undercosts imports, since feed-in prices are far
  lower than general prices). Treat pre-fix dashboard cost history as
  invalid; bills remain the financial source of truth (per the assessment's
  recommendation).
- Consumers of the cost statistic (e.g. `Battery Import Cost Today`
  template sensor, ROI daily sensors) become meaningful from today onward.

## Outcome

PASS
