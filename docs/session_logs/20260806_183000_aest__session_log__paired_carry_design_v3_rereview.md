# Session Log — Paired carry design v3 independent re-review

**AI-WRITE-SYNC:** `slate-numbat-orrery-5138`

**Timestamp (AEST):** 2026-08-06 18:30:00
**Host/context:** local repository `/Users/rich/HomeAssistant` on `main`; live Home Assistant host `ha` (`192.168.1.9`), read-only
**Previous marker observed:** `copper-koala-isobar-4827` from commit `81306ca` and `/config/docs/session_logs/20260806_171501_aest__session_log__paired_carry_design_v3_review_fixes.md`

## Scope

Independent adversarial re-review of paired-carry design v3, per §17 of that
document. Documentation only. No package, helper, script, automation, entity,
decision path or actuator change; no shadow implemented or deployed.

## Protocol checks before first write

- Commit `81306ca` (not authored by this session) inspected with
  `git show --stat`: no `*PROTOCOL*` or `*CHECKLIST*` file touched, and no path
  outside `docs/` and `config/docs/`. Documentation-only claim confirmed by path.
- Predecessor marker `copper-koala-isobar-4827` observed and reported to Rich.
- New marker `slate-numbat-orrery-5138` verified absent from the worktree and all
  commit history, and declared to Rich, before the first write.
- §17 required not overwriting either predecessor review and a new
  `-v3-rereview-<date>` filename; both verified after writing — all four
  paired-carry documents present and distinct.
- Commit path-scoped to the three new artifacts. `scripts/sync-ha-down.sh` not
  run (its `rsync --delete` would destroy repo-only content under `config/`).

## Outcome

**FAIL** for the design contract only — do not begin implementation.
New findings: 1 × P0, 3 × P1, 3 × P2. **Residual v2 findings: none.**

All eleven v2 findings verified closed, several better than asked — notably §8.2
(bridge now a hard `would_sell` dependency with the legacy gap demoted to a named
observation-only diagnostic) and §13.2 (replay reconceived as decision robustness
with an explicit null profit-confidence interval).

**P0-1 — the P90 solar reservation blocks the design's primary campaign shape.**
The v2 direction defect is fixed, but fixing it removed the 25% haircut that had
been masking a modelling error underneath: §7.1 reserves *gross forecast PV*
rather than PV that would actually have entered the battery. Measured from the
live Solcast file against live `physical_charge_headroom_kwh = 21.52 kWh`:

| Window | P90 reserved | Adjusted headroom | 4 kWh lot |
|---|---:|---:|---|
| 03:00→17:00 overnight buy → evening sale | 34.96 kWh | 0 | blocked |
| 11:00→17:00 midday buy → evening sale | 21.94 kWh | 0 | blocked |
| 03:00→09:00 pre-dawn only | 4.28 kWh | 17.24 kWh | starts |

Only the least valuable shape can start; the evening-peak sale that generated the
entire value case cannot. Fixture 16 tests monotonicity and every failure mode but
never asserts the gate can pass, so it would not have caught this.

P1s: the anchor comparison does not state total vs grid-attributed stored gain
(the two diverge exactly when solar co-charges, i.e. during the cheapest buys);
the fixed 4.000 kWh attribution has no tolerance band and no over-delivery rule;
§4's start conditions omit sell-budget feasibility.

## Validation evidence

- Canonical/mirror re-review: `cmp` passed; SHA-256
  `505913b9fefaf3da1d4a22aa1530ff959e6827739e2d065410ddebf6f407d155`, equal local
  and live. Both predecessor reviews confirmed present and unmodified.
- §2 re-derived from first principles; §2.5 recomputed independently at the 4 kWh
  lot (`D = 3.52`, `F = $0.1056`, `S = 2.0373 / 2.5467`, profit `$0.0764`) — correct.
- Derived anchor tolerance checked across charge rates from 9.9 kW down to where
  the strict inequality binds (~0.4 kW); the contract is self-checking as claimed.
- Solar integrals computed read-only from `/config/solcast_solar/solcast.json`
  over three candidate windows; headroom read live.
- Force Charge frequency measured over 20 days: present on 18 of 20 days, so
  qualifying buy intervals exist for a soak.
- All Recorder and filesystem access read-only. No executable/live change.

## Incidental observation (not a review finding)

2026-07-30 shows **529 transitions into `Force Charge`** against a 1–8/day
baseline across the other nineteen days, versus a project target of <15
work-mode changes/day. Unrelated to this design; flagged for a separate look.

## Files touched

Local repository:

- `docs/brain_v4/paired-carry-shadow-design-v3-rereview-20260806.md` (new)
- `config/docs/brain_v4/paired-carry-shadow-design-v3-rereview-20260806.md` (new mirror)
- `config/docs/session_logs/20260806_183000_aest__session_log__paired_carry_design_v3_rereview.md` (new mirror of this log)

Live host:

- `/config/docs/brain_v4/paired-carry-shadow-design-v3-rereview-20260806.md` (new, documentation only)
- `/config/docs/session_logs/20260806_183000_aest__session_log__paired_carry_design_v3_rereview.md` (new)

## Next actions

- Fix the solar reservation to a battery-bound quantity and add the "campaign can
  start on a sunny forecast" fixture; resolve the three P1s.
- Note the pattern across three rounds: each correct fix has exposed the next
  layer (arithmetic → instrument → physical model). The architecture has been
  stable since v2 and none of the outstanding work touches it.
- Do not implement or promote either variant until a revision returns PASS or
  PASS_WITH_NOTES and Rich explicitly authorises implementation.
