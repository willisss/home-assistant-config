# Session Log — Paired carry design v2 independent re-review

**AI-WRITE-SYNC:** `verdant-pangolin-sextant-2951`

**Timestamp (AEST):** 2026-08-06 17:15:00
**Host/context:** local repository `/Users/rich/HomeAssistant` on `main`; live Home Assistant host `ha` (`192.168.1.9`), read-only
**Previous marker observed:** `indigo-ibis-keystone-6384` from commit `4c9d8e8` and `/config/docs/session_logs/20260806_155432_aest__session_log__paired_carry_design_v2_review_fixes.md`

## Scope

Independent adversarial re-review of the revised paired-carry design, per §17 of
that document. Documentation only. No package, helper, script, automation,
entity, decision path or actuator change; no shadow implemented or deployed.

## Protocol checks before first write

- Commit `4c9d8e8` (not authored by this session) inspected with
  `git show --stat`: touches no `*PROTOCOL*` or `*CHECKLIST*` file, and no path
  outside `docs/` and `config/docs/`. No protocol changed; the revision's
  documentation-only claim is confirmed by path inspection.
- Predecessor marker `indigo-ibis-keystone-6384` observed and reported to Rich.
- New marker `verdant-pangolin-sextant-2951` verified absent from the worktree
  and from all commit history, and declared to Rich, before the first write.
- Commit kept path-scoped to the three review artifacts; unrelated pre-existing
  dirty worktree content was not staged. `scripts/sync-ha-down.sh` deliberately
  not run (its `rsync --delete` would destroy repo-only content under `config/`).

## Outcome

**FAIL** for the design contract only — do not begin implementation.
New findings: 2 × P0, 4 × P1, 5 × P2. **Residual v1 findings: none.**

All sixteen v1 findings verified closed against source, including an independent
re-derivation of §2 and a recomputation of the §2.5 fixture. The architecture is
accepted. Both new P0s were introduced by the fixes themselves:

- **P0-1** — the fix for v1-P0-2 (fixed 1 kWh lot) put the position below the
  noise floor of the instruments §3.2 names, so §3.3 buy confirmation cannot
  discriminate. Measured: `fox_battery_soc` is integer % (0 of 171 states in 3
  days carried a decimal) ⇒ 0.4032 kWh quantum, against
  `ANCHOR_RECONCILE_TOL = 0.750 kWh` and a 0.25–1.00 kWh lot;
  `brain4_fast_soc_kwh` carries ~0.276 kWh/h of bias by the design's own note;
  and 35.2% of 420 real SoC anchor gaps over 7 days exceed the required 30-minute
  window (max 178 min), which also makes the §14 soak gate unreachable.
- **P0-2** — the fix for v1-P2-16 applies `brain4_solar_haircut_pct` in the
  anti-protective direction: reserved solar is subtracted from the permitted buy,
  so haircutting *increases* the grid buy. The percentile entering the integral
  is also never named. Corroborated by
  `config/scripts/brain4_solar_sufficiency_shadow.py:711`, which already tags
  itself `weather_use="context-and-confidence-not-second-solcast-haircut"`.

P1s: interim bridge gate cites a non-existent `current_combined_bridge_gap_kwh`;
the hard SoC anchor expression is dimensionally wrong and
`fox_bms_kwh_remaining` is a misnamed capacity constant; the shared day-anchored
sell budget is undefined across midnight; the replay sensitivity band measures
decision robustness but is presented as physical uncertainty.

## Validation evidence

- Canonical/mirror re-review document: `cmp` passed; SHA-256
  `9d65d95239af6e9fa816c88ce8b9a6088a1a14ef737f3f9867999ae70a2a7286`, equal
  local and live.
- Live entity resolution: all sources cited in §§3.2, 5.3, 7 and 9 resolve,
  including the `brain4_solar_forecast_archive` table (15,840 rows) and
  `/config/solcast_solar/solcast.json` (9,599 rows, single site, keys
  `pv_estimate`/`pv_estimate10`/`pv_estimate90`, `last_updated` 2026-08-06
  05:10 UTC). One correction: `brain4_sell_floor_soc` is a sensor (live 30), not
  an `input_number`.
- Bridge sign convention verified correct: `sensor.brain4_bridge_gap_kwh`
  `−13.15` with status `SURPLUS`, `selector` exactly `earliest eligible`.
- All Recorder access was read-only `SELECT`.
- Executable/live controller changes: none. Shadow entities created: none.

## Files touched

Local repository:

- `docs/brain_v4/paired-carry-shadow-design-rereview-20260806.md` (new)
- `config/docs/brain_v4/paired-carry-shadow-design-rereview-20260806.md` (new mirror)
- `config/docs/session_logs/20260806_171500_aest__session_log__paired_carry_design_v2_rereview.md` (new mirror of this log)

Live host:

- `/config/docs/brain_v4/paired-carry-shadow-design-rereview-20260806.md` (new, documentation only)
- `/config/docs/session_logs/20260806_171500_aest__session_log__paired_carry_design_v2_rereview.md` (new)

## Next actions

- Address the two P0s and four P1s in a third revision; the fixes are bounded and
  none requires re-architecting.
- Note that P0-1 and the v1-P0-2 fix are coupled: resize the lot from measurement
  requirements and bound exposure by cash, keeping the position fixed so the
  degenerate maximizer stays closed.
- Do not implement or promote either variant until a revision returns PASS or
  PASS_WITH_NOTES and Rich explicitly authorises implementation.
