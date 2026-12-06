# Session log — Brain4 and Brain v5 shadow analysis (read-only)

- **Timestamp:** 2026-11-14 07:27 AEST (live reads 07:22–07:35 AEST)
- **AI-WRITE-SYNC:** amber-finch-meridian-2907 (previous observed: slate-willow-compass-4471)
- **Work Item:** Azure Boards Task #471, read-only analysis requested by Rich
- **Host/context:** Claude Code on Rich's Mac; live reads over SSH (Core REST GET,
  Recorder SELECT, `docker exec` reads of the v5 app's private `/data`, app logs)
- **Scope:** current state of Brain4, status and evidence of the independent
  Brain v5 shadow, comparison and readiness. No configuration, helper,
  controller, app or physical-device change. The only writes are this log
  (repo + live mirror) and Task 471.

## Actions performed

- Read `AGENTS.md`, the agent operating contract, `START_HERE.md`,
  `brain_v4/CURRENT_MODEL.md`, the `brain_v5` design/requirements/runbook and
  the v5 app source (`planner.py`, `sources.py`, `app.py`, `policy.json`).
- Read live Brain4 controller, safety and shadow entity states.
- Queried 30 days of Recorder history for `select.fox_work_mode` and
  `sensor.brain4_reason`, and hourly long-term statistics for Fox grid
  import/export totals and Amber general/feed-in prices.
- Read the v5 app's `latest.json`, its one archive file
  (`inputs-2026-11-13.jsonl`, 108 snapshots) and its cycle log lines.

## Findings

### Brain4 (live controller)

- Armed, `Auto`, shadow mode off, data fresh, applying `Self Use` at 56% SoC;
  bridge `SURPLUS`. Home Assistant Core had restarted about 06:43 AEST.
- 30 days of work mode: Self Use 94.7%, Force Charge 26.7 h, Feed-in First
  11.1 h, Force Discharge 5.7 minutes (one `HARD_SELL`, 12 Nov).
- 30 days of grid energy (hourly-statistics approximation, excludes fixed
  fees): import 281.5 kWh at about 9.7 c/kWh, export 19.0 kWh at about
  7.0 c/kWh, net about AUD 26 (about AUD 0.87/day). Zero kWh was exported
  between 17:00 and 20:00 on any day.
- From 1 to 13 November the realised 17:00–20:00 feed-in price averaged
  24.8 c/kWh against a 09:00–15:00 buy price averaging 6.1 c/kWh. The spread
  after an 88% round trip was positive on 13 of 13 days (mean +17.9 c/kWh).
  From 15 to 31 October the same spread averaged -0.6 c/kWh.
- `sensor.brain4_shadow_scorecard` is `degraded`: the solar sufficiency sensor
  is `unavailable` after the restart, so the insurance decision input is
  `invalid`. The insurance canary is disabled, so there is no live effect.
- `counter.brain4_apply_cooldown_block_count` is still `unavailable` after the
  restart. The live `brain4_apply.yaml` does not carry the repo's cooldown
  counter split (repo ahead, per the Task 469 reconcile log), so
  `CURRENT_MODEL.md` describes the repo copy here, not live.
- `select.fox_work_mode` recorded 226 sub-second Force Charge/Self Use flips on
  30 October (13:10:48–49) and 139 on 4 November, plus 19 brief `Back-up` and
  8 `unknown` states in 30 days. Cause not diagnosed.
- The EV hard maximum read 16 A (32 A at the September snapshot).

### Brain v5 (independent shadow)

- `local_brain5_shadow` 0.1.0 is running (container up 9 hours), status
  `observing`, mature load profile (minimum six days per bucket), no missing
  evidence sources, `actuation_path=none`.
- Cycle validity since install: 338 `observing`, 173 `price_stale`, 3
  `current_price_interval_invalid`, 2 `missing_timestamp` (65% valid). The
  Amber current-price sensor reports once per five-minute interval and the
  app's limit is 180 s, so the plan goes invalid for part of most intervals.
- The archive keeps the first cycle of each five-minute bucket, which is when
  the price is stalest: 90 of 108 archived snapshots are invalid (86
  `price_stale`), and none is valid after 02:20 AEST.
- `advisory_mode` reports `Force Charge` for any battery charging, including
  solar-only charging. At 07:26 it advised `Force Charge` with 2.09 kW PV,
  0.41 kW demand, +1.69 kW battery and 0.00 kW grid import.
- The 07:26 central plan (20.6 h horizon): import 17.0 kWh, export 15.5 kWh,
  battery throughput 46.6 kWh, forecast conditional benefit AUD 3.27 against a
  baseline that neither imports nor exports. It buys about 10 kWh at about
  11 c/kWh between 10:00 and 12:00 and exports 14.3 kWh at a forecast
  40–44 c/kWh between 17:00 and 20:00. The stress plan benefit was AUD 6.63.
- The forecast evening feed-in of 40–44 c/kWh is above the highest realised
  hourly mean feed-in of the last 30 days (31.1 c/kWh).
- The plan imports 5.2 kWh at about 27 c/kWh in its final hour (03:00) to meet
  the equal-terminal-energy constraint.
- Overnight (22:39–02:20) 11 of 18 valid archived plans advised
  `Force Discharge` at 14–24 c/kWh feed-in, while Brain4 stayed in Self Use.

## Files touched

- Local: this log only.
- Remote: mirror at
  `/config/docs/session_logs/20261114_072706_aest__session_log__brain4_brain5_analysis.md`.
- Azure Boards: Task 471 created.
- Temporary query extracts were kept in the session scratch directory, outside
  the repository.

## Validation evidence

- Recorder query returned 1,056 work-mode rows spanning 15 October 08:29 to
  14 November 06:44 AEST and 719 hourly statistics rows per series.
- v5 cycle counts come from the app's own log lines; the archive counts come
  from parsing all 108 archive lines.
- The v5 `Force Charge` labelling was confirmed in `planner.py` (the advice
  tests only the sign of battery flow) and in the 07:26 live plan.
- The cashflow figures use hourly mean prices against hourly energy deltas;
  they are an approximation, not a bill reconciliation.

## Outcome

PASS_WITH_NOTES. Analysis delivered to Rich in the session. Not committed:
the current branch is `work-item/469-live-reconcile` with unrelated pending
changes, and no commit was requested.

## Next actions

- Decide whether to raise Work Items for: the v5 price-freshness limit and
  archive sampling; the v5 `Force Charge` advisory label; the Brain4
  solar-sufficiency sensor outage; the work-mode flip storms; and the
  `brain4_apply.yaml` repo-versus-live difference already noted under Task 469.
- Decide whether the summer evening export window should be evaluated for
  Brain4 now or left to the v5 soak.
