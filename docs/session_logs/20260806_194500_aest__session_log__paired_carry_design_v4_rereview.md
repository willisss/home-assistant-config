# Session Log — Paired carry design v4 independent re-review

**AI-WRITE-SYNC:** `russet-marlin-cadence-8306`

**Timestamp (AEST):** 2026-08-06 19:45:00
**Host/context:** local repository `/Users/rich/HomeAssistant` on `main`; live Home Assistant host `ha` (`192.168.1.9`), read-only
**Previous marker observed:** `amber-wallaby-gyroscope-2649` from commit `9546d83` and `/config/docs/session_logs/20260806_183001_aest__session_log__paired_carry_design_v4_review_fixes.md`

## Scope

Independent adversarial re-review of paired-carry design v4, per §17 of that
document. Documentation only. No package, helper, script, automation, entity,
decision path or actuator change; no shadow implemented or deployed.

## Protocol checks before first write

- Commit `9546d83` (not authored by this session) inspected with
  `git show --stat`: no `*PROTOCOL*` or `*CHECKLIST*` file touched, no path
  outside `docs/` and `config/docs/`. Documentation-only claim confirmed by path.
- Predecessor marker `amber-wallaby-gyroscope-2649` observed and reported.
- New marker `russet-marlin-cadence-8306` verified absent from worktree and all
  commit history, and declared, before the first write.
- §17's required `-v4-rereview-` filename honoured; all three predecessor reviews
  verified present and unmodified after writing.
- Commit path-scoped to the three new artifacts. `scripts/sync-ha-down.sh` not
  run (`rsync --delete` would destroy repo-only content under `config/`).

## Outcome

**PASS_WITH_NOTES** for the design contract. **0 P0, 1 P1, 3 P2.**
All seven v3 findings verified closed. First passing grade in four rounds.

The contract could not be broken by re-derivation or by testing its claims
against live data. Two specific claims were verified rather than accepted:

- **§7.1's worked example reproduces to 0.01 kWh.** Recomputed independently:
  gross P90 `34.96`, net of the live Step-3 profile `22.54`, adjusted at 32.00
  kWh headroom `9.46`, blocked at 21.52 kWh. Document states 34.96 / 22.53 /
  9.47 / blocked.
- **Every load-profile gate §3.2 names exists and is satisfiable**, and the
  builder does not silently truncate: probed at `--hours` 6/14/18/24, all
  returned `hours_capped=False`, `hours_covered=24`, 24-hour profile.

**Empirical validation of the repaired solar gate.** Joint screen over the
retained window: of 100 qualifying price pairs, **49 also pass the v4
solar-adjusted headroom gate**, across **8 days in 2 clusters**, with a median
adjusted headroom of 3.9 kWh against a 4.0 kWh threshold — calibrated at its
operating point. This closes v3-P0-1 empirically, not just on paper.

**P1 — the soak gate is not reachable at the observed event rate.** §14 wants ≥5
confirmed campaigns across ≥2 clusters; §5.2 caps this at one campaign per day;
and §3.3 requires ≥3.950 kWh of grid-attributed import in a qualifying interval.
Measured over 20 days, only **3 of the 8 solar-surviving days** reached 3.95 kWh
of cheap-window battery charge — and that is an upper bound, since
`fox_battery_charge` is total charge, not the grid-attributed fraction. Implied
soak duration is roughly five to seven weeks, which §14 does not state. Fixes
offered: state the derived duration, move frequency evidence to replay, make the
plan/confirm gap the primary phase-A output, and measure grid-attributed
cheap-window charge volume before committing to the 4 kWh lot.

P2s: the 5-minute sell-budget margin is the only constant not evidence-derived;
the solar gate is pre-buy-only and never re-evaluated (unstated); the
P90-solar/P50-load percentile pairing is unjustified and not uniformly
conservative, and §1 still cites the unqualified 100-pair figure.

## Validation evidence

- Canonical/mirror re-review: `cmp` passed; SHA-256
  `80170bb9f1f09b404ff80921b7031ae472da571fd3ceae30edfb613aad9f197a`, equal local
  and live. All three predecessor reviews present and unmodified.
- Joint screen computed from `amber_forecast_archive`,
  `brain4_solar_forecast_archive`, Recorder SoC history and the live Step-3
  profile. **Method defect caught and corrected:** the first run returned a
  spurious "0 of 100" because `FROM_UNIXTIME` on a float timestamp emits
  microseconds and the parser discarded every SoC row into a bare `except`,
  leaving the series empty. Caught by an empty-distribution check, fixed with
  `FLOOR()`, screen re-run; the 49-of-100 figure is from the corrected run. Same
  silent-fallback-produces-plausible-zero class this project has recorded before;
  noted in the review so the number can be re-derived.
- Charge-volume feasibility from 13,014 `sensor.fox_battery_charge` samples over
  20 days, restricted to sub-20 c intervals.
- All Recorder, filesystem and script access read-only. No executable/live change.

## Files touched

Local repository:

- `docs/brain_v4/paired-carry-shadow-design-v4-rereview-20260806.md` (new)
- `config/docs/brain_v4/paired-carry-shadow-design-v4-rereview-20260806.md` (new mirror)
- `config/docs/session_logs/20260806_194500_aest__session_log__paired_carry_design_v4_rereview.md` (new mirror of this log)

Live host:

- `/config/docs/brain_v4/paired-carry-shadow-design-v4-rereview-20260806.md` (new, documentation only)
- `/config/docs/session_logs/20260806_194500_aest__session_log__paired_carry_design_v4_rereview.md` (new)

## Next actions

- Resolve the single P1 with a short revision to §§13–14; the P2s may be folded
  into the same pass. Under the document's own rule, implementation waits on P1
  resolution.
- Before committing to the 4 kWh lot, measure grid-attributed cheap-window charge
  volume directly — the dominant blocker on this data is charge volume, not price
  or solar.
- Implementation still requires Rich's explicit authorisation; the bridge
  redesign remains a hard dependency for anything on the sell path.
