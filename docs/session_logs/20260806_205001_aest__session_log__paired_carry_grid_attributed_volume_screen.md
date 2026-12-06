# Session Log — Paired-carry direct grid-attributed volume screen

**AI-WRITE-SYNC:** `saffron-otter-compass-5821`

**Timestamp (AEST):** 2026-08-06 18:39:59 (live-host clock)
**Filename-order note:** the immutable predecessor was named `20260806_205000`
while the live host clock was 18:39. This log uses monotonic filename timestamp
`20260806_205001` so the newest transaction marker remains the lexically newest
canonical session log; the actual clock time is preserved above.
**Host/context:** local repository `/Users/rich/HomeAssistant` on `main`; live
Home Assistant host `ha` (`192.168.1.9`)
**Previous marker observed:** `viridian-tapir-lodestar-9174` from commit
`d6a74fa496c88b005f33d17f6b5793ea677524d6` and
`/config/docs/session_logs/20260806_205000_aest__session_log__paired_carry_design_v5_closeout_rereview.md`

## Scope

Run and publish the v5 design's §13.3 pre-build direct grid-attributed volume
screen. Recorder and permanent-archive queries were SELECT-only. No package,
helper, script, automation, entity, service call, dashboard action, decision
consumer, reload, actuator or live controller behaviour was created or changed.
No shadow was built.

## Session Sync Checklist

- **A) Repository identity:** `/Users/rich/HomeAssistant`, Git worktree,
  `origin git@github.com:willisss/home-assistant-workspace.git`, branch `main`,
  starting HEAD `d6a74fa496c88b005f33d17f6b5793ea677524d6`. Pass.
- **B) Canonical docs:** all eight required protocol/current-state/handoff files
  present. Pass.
- **C) Protocol signature:** HEAD and its session log both carried
  `viridian-tapir-lodestar-9174`; observed marker and new unused marker
  `saffron-otter-compass-5821` were reported before the first repository write;
  README protocol links present. Commit `d6a74fa` touches no protocol/checklist
  file and no path outside `docs/` / `config/docs/`. All five predecessor
  reviews remained distinct and unmodified. Pass.
- **D) Remote logging path:** `/config/docs/session_logs/` exists; predecessor
  log was readable and the latest filename before this transaction. Pass.
- **E) Live baseline:** controller armed `on`; shadow mode `off`; retired v2
  automation absent; data fresh `True`; decision and inverter mode `Self Use`;
  bridge `COVERED`; overnight required `14.66 kWh`; EV effective current
  `0 A`; export curtailment `off`; export limit `30000 W`; friction `0.03`;
  solar haircut `25%`. Pass.
- Full `scripts/sync-ha-down.sh` was not run because it uses `rsync --delete`
  and the worktree contains unrelated modified/untracked files. Exact files,
  hashes and destinations were verified directly.

## Screen result

**SCREEN COMPLETE — volume feasible but sparse.**

- Reproduced exactly 100 observed-cost price candidates from the retained archive.
- Correct UTC handling plus the design's `4 / 9.9 * 60 = 24.2424 minute`
  planned buy end produced 46 battery-bound solar survivors over 6 days and
  2 clusters.
- All 46 had valid raw grid/charge sources. Three contiguous proxy buy legs
  crossed above the 20 c/kWh buy ceiling, leaving 43 fully cheap windows.
- Two of the 43 reached both 3.950 kWh total charge and 3.950 kWh direct
  grid-attributed import. Both were on 2026-07-29 during one existing
  `Force Charge` episode, so the one-campaign-per-day rule leaves one
  confirmable date and one confirmation-stage cluster.
- One confirmable date in 19.2061 days implies 38.4 days (5.5 weeks) to two
  distinct-date phase-A confirmations if the rate repeats. This is a planning
  estimate, not a forecast.

The event-level grid-attributed distribution across 43 windows was min 0,
P25 0.0018, median 0.0042, P75 0.0057, max 4.3993 kWh. The two qualifying
windows began 12:26:59 and 12:56:59 AEST on 29 July and measured 4.3992 and
4.3993 kWh grid-attributed respectively.

## Upstream evidence correction

The prior 49/100, 8-day solar result is superseded. Both permanent archive
scripts explicitly serialize UTC into timezone-naive DATETIME values. A direct
join matched archive `2026-08-06 04:56:47` to originating Recorder
`2026-08-06 14:56:47.753175 AEST`.

Treating the archive timestamp as AEST reproduces the old result exactly:
49/100, 8 days, 2 clusters. Correct UTC produces 45 survivors when integration
starts at buy and 46 when it starts at the contract's planned buy end; 25- and
30-minute buy-end sensitivities also return 46. Corrected solar-stage evidence
still spans two clusters, so the architecture/design PASS is not overturned,
but the old empirical headline and v4 daily-charge proxy must not be reused.

The 937 archive-union / 647 cheap headline also used a different population
convention from the buy side: at the frozen cutoff there are 925 distinct buy
source timestamps and 648 cheap buy snapshots. The exact 100 price candidates
reproduce under the explicit buy-side convention.

## Source and parser evidence

- Raw `sensor.fox_grid_consumption`: 36,193 rows; all 36,193 fractional
  timestamps parsed; 0 parser errors.
- Raw `sensor.fox_battery_charge`: 8,733 rows; all 8,733 fractional timestamps
  parsed; 0 parser errors.
- `sensor.amber_general_price`: 4,733 rows; all 4,733 fractional timestamps
  parsed; 0 parser errors.
- `sensor.fox_battery_soc`: 867 rows; all 867 fractional timestamps parsed;
  0 parser errors.
- `brain4_solar_forecast_archive`: 14,872 rows; 0 parser errors.
- Every required series was non-empty. Invalid rows in the full Recorder query
  did not intersect a solar-surviving measurement window.
- Load builder: `ev_subtracted=true`, `ratio_ok=true`,
  `hours_capped=false`, `hours_covered=24`, `samples_min=6`, no error.
- `insufficient_measurement_evidence` is treated as a replay/report outcome,
  not a §10 sensor state; it was not returned.

## Investigation recoveries

- The first broad probe integrated every ≤20 c/kWh interval on the eight
  previously reported days. It correctly returned
  `insufficient_measurement_evidence` because that population was broader than
  the 49 reviewed opportunities and exact-attribute parser accounting was not
  clean. No state changed. The result was discarded.
- A strict-below-20 c/kWh sensitivity did not reconcile the old daily totals.
  Candidate-window probing then reproduced the 100-event price set and isolated
  the timestamp interpretation as the cause.
- The old 49-event result was deliberately reproduced under the wrong AEST
  interpretation before correcting to UTC; this distinguishes a causal
  timestamp defect from an incidental threshold difference.
- Temporary analysis scripts were created outside the repository, executed
  read-only inside Home Assistant Core, and deleted before handoff. No script was
  installed on the box or committed.

## Files touched

Local repository:

- `docs/brain_v4/paired-carry-grid-attributed-volume-screen-20260806.md`
- `config/docs/brain_v4/paired-carry-grid-attributed-volume-screen-20260806.md`
- `docs/START_HERE.md`
- `config/docs/START_HERE.md`
- `docs/brain_v4/CURRENT_STATE.md`
- `config/docs/brain_v4/CURRENT_STATE.md`
- `config/docs/session_logs/20260806_205001_aest__session_log__paired_carry_grid_attributed_volume_screen.md`

Live host:

- `/config/docs/brain_v4/paired-carry-grid-attributed-volume-screen-20260806.md`
- `/config/docs/START_HERE.md`
- `/config/docs/brain_v4/CURRENT_STATE.md`
- `/config/docs/session_logs/20260806_205001_aest__session_log__paired_carry_grid_attributed_volume_screen.md`

Remote pre-change backups:

- `/config/docs/START_HERE.md.bak_pre_paired_carry_grid_screen_20260806_183916`
- `/config/docs/brain_v4/CURRENT_STATE.md.bak_pre_paired_carry_grid_screen_20260806_183916`

## Validation evidence

- Canonical/mirror `cmp`: passed for the report, `START_HERE.md` and
  `CURRENT_STATE.md`.
- `python3 config/scripts/brain4_documentation_audit.py`: PASS (63 active
  helpers; 218 documented exact entities).
- `git diff --check` on all six documentation paths: pass.
- Local/live SHA-256 equality:
  - report: `24bc5662d7909eabf9d3a4e8e7e4e3b333d45de6f2fac8f8e8bfe05a26746b7f`
  - `START_HERE.md`: `839e6225c5e2475978784fdae6960eaf077b4bfa9a503a8f5cf6237d6e935066`
  - `CURRENT_STATE.md`: `17bf4673029fcf5e8ac83446c76006a61878c6a8ba37567e50889034cc98277c`
- Executable/live-controller delta: none; no Home Assistant configuration
  validation or reload was required for documentation-only files.

## Outcome

**PASS_WITH_NOTES.** The required direct grid-attributed screen is complete,
mirrored, published and re-derivable. It demonstrates that 4 kWh is possible but
sparse. The design remains PASS; implementation is not authorised.

## Next actions

1. Rich decides whether the observed one-confirmable-date-per-19.2-days rate is
   sufficient to authorise an isolated observation-only build.
2. If approved, pure-engine fixtures/replay must treat custom archive DATETIME
   values as UTC-naive and must retain the event-level funnel.
3. Phase A still needs two confirmed campaigns on distinct dates; the current
   planning estimate is about 5.5 weeks.
4. The bridge redesign remains a hard dependency for anything on the sell path.
