# Session Log - Corrected FoxESS Battery Counter Package

- Timestamp: 2026-07-15 11:34:26 AEST
- Host/context: Local Mac (Claude Code), SSH to `ha`, HA REST API, recorder MariaDB (read-only).
- Scope: Add bias-corrected battery charge/discharge counters for consumers of the raw FoxESS registers (which overcount discharge ~4.3 kWh/day, see 20260715_111550 log), and rewire Battery Degradation Cost Today to use them.

## Changes Deployed

New package `/config/packages/fox_corrected_counters.yaml`:
- `input_number.fox_phantom_discharge_kw` (0.18) — tunable phantom-draw rate.
- Persisted accumulators `input_number.fox_corrected_{charge,discharge}_total_kwh`
  driven by a 1-minute automation integrating `(invbatpower - phantom)`
  (positive = discharging; restart-safe, same pattern as the cost-basis
  tracker). Deadband skips ticks when |invbatpower| < 0.02 kW (contactor
  likely open; recorder shows ~8.6 h/week in that state — accumulating
  -phantom there would fabricate ~0.2 kWh/day of charge).
- Template sensors `Fox Battery {Charge,Discharge} Total Corrected`
  (state_class total_increasing, recorder-statistics friendly),
  `Fox Battery {Charge,Discharge} Today Corrected` (midnight-anchored via
  day-start snapshot helpers + 00:00 automation — NOT utility_meter, which
  is not YAML-reloadable on this HA version and would have needed a core
  restart), and diagnostic `Fox Battery Counter Bias Since Cutover kWh`
  (raw minus corrected discharge; expected to grow ~4.3 kWh/day, directly
  measuring the firmware bias going forward).
- Totals seeded to the raw registers at cutover (charge 3011.1 /
  discharge 3716.4) for scale continuity; day-start anchors seeded to the
  same values, so "today" counts from ~11:30 AEST on deploy day only.

`/config/templates.yaml`:
- `Battery Degradation Cost Today (AUD)` now sources
  `sensor.fox_battery_discharge_today_corrected` (falls back to the raw
  register if the corrected sensor is unavailable).

## Course corrections during deploy (recorded for honesty)

1. First version used `utility_meter` for dailies; `utility_meter/reload`
   returned 400 (service absent on this HA version) — replaced with
   midnight-anchored template dailies to avoid a core restart.
2. The replacement initially produced duplicate `input_number:` /
   `automation:` / `template:` keys in the package (invalid YAML);
   restructured into single merged blocks and re-validated (pyyaml parse +
   `check_config`) before upload.
3. A zsh word-splitting bug made the first day-start seeding a no-op;
   re-run explicitly and verified.

## Validation Evidence

- `check_config` valid at each step; input_number/template/automation
  reloads OK.
- Accumulator confirmed ticking pre-deadband-patch (discharge total
  3716.4 -> 3716.41 with battery discharging 0.534 kW) and post-merge
  (3716.4224 at day-start seed).
- All five template sensors and both automations present after reload.
- Docker log sweep: no new errors (only pre-existing Shelly/icloud3 noise).
- Post-seed accumulation check of the Today Corrected sensors ran in the
  background after this log was written; result recorded in the repo commit
  message if it completed before commit.

## Files Touched

Remote: `/config/packages/fox_corrected_counters.yaml` (new),
`/config/templates.yaml`.
Local repo: same via sync-ha-down.sh + this session log.

## Outcome

PASS_WITH_NOTES (three deploy course-corrections, all resolved and verified)

## Next Actions

- After 48 h: `Fox Battery Counter Bias Since Cutover kWh` should read
  ~8-9 kWh; if it trends materially away from 4.3/day, tune
  `input_number.fox_phantom_discharge_kw`.
- Optional later: repoint ROI/dashboard consumers of raw
  charge/discharge_today at the corrected dailies.
