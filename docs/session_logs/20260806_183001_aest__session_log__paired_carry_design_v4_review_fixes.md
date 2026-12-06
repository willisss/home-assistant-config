# Session Log — Paired-carry design v4 re-review fixes

**AI-WRITE-SYNC:** `amber-wallaby-gyroscope-2649`

**Timestamp (AEST):** 2026-08-06 17:06:24 (live-host clock)
**Filename-order note:** the immutable predecessor was named `20260806_183000`
while the live host clock was 17:06. This log uses monotonic filename timestamp
`20260806_183001` so the newest transaction marker remains the lexically newest
canonical session log; the actual clock time is preserved above.
**Host/context:** local repository `/Users/rich/HomeAssistant` on `main`; live
Home Assistant host `ha` (`192.168.1.9`)
**Previous marker observed:** `slate-numbat-orrery-5138` from commit
`08adc2d85d27ddd1c41778739e74f759449b8a67` and
`/config/docs/session_logs/20260806_183000_aest__session_log__paired_carry_design_v3_rereview.md`

## Scope

Revise the paired-carry design contract to address the v3 independent review's
1 P0 / 3 P1 / 3 P2 findings. Documentation only. No engine, package, helper,
sensor, automation, service call, dashboard action, decision consumer, reload,
actuator or live controller behaviour was created or changed. No shadow was
built. The separately reported 2026-07-30 Force Charge flapping observation was
not investigated or remediated in this transaction.

## Session Sync Checklist

- **A) Repository identity:** `/Users/rich/HomeAssistant`, Git worktree,
  `origin git@github.com:willisss/home-assistant-workspace.git`, branch `main`,
  starting HEAD `08adc2d85d27ddd1c41778739e74f759449b8a67`. Pass.
- **B) Canonical docs:** all eight required protocol/current-state/handoff files
  present. Pass.
- **C) Protocol signature:** HEAD and its session log both carried
  `slate-numbat-orrery-5138`; observed marker and new unused marker
  `amber-wallaby-gyroscope-2649` were reported before the first write; README
  protocol links present. `08adc2d` touches no protocol/checklist file and no
  path outside `docs/` / `config/docs/`. All three predecessor reviews remained
  distinct and unmodified. Pass.
- **D) Remote logging path:** `/config/docs/session_logs/` exists; predecessor
  log was readable and the latest filename before this transaction. Pass.
- **E) Live baseline:** controller armed `on`; shadow mode `off`; retired v2
  automation absent; data fresh `True`; decision `Self Use`; inverter mode
  `Self Use`; bridge `COVERED`; EV effective current `0 A`; export curtailment
  `off`; export limit `30000 W`; friction `0.03`; solar haircut `25%`.
  Overnight required was `16.08 kWh`, slightly above the checklist's approximate
  5–15 band but far below its explicit 80+ fault threshold; recorded as a note,
  not an incident.
- The v3 review already recorded the historical 529 Force Charge transitions on
  2026-07-30 as an incidental observation. No live flapping was present in this
  baseline and no remediation was attempted.
- Full `scripts/sync-ha-down.sh` was deliberately not run because it uses
  `rsync --delete` and the worktree contains unrelated modified/untracked files.
  Exact predecessor logs, document hashes and destinations were verified
  directly read-only instead.

## Review fixes written

1. **P0-1 / battery-bound solar:** replaced gross-P90 reservation with literal
   P90 net of the exact Step-3 `profile_kw_median` house-load profile, then
   bounded total reservation by physical battery headroom. The adapter invokes
   the existing SELECT-only load builder for the same snapshot/as-of time and
   requires its EV-subtraction, ratio, coverage and error gates. The 1.0
   multiplier, no-second-haircut rule and monotonic safety direction remain.
2. **P0-1 / pass-side fixture:** added the missing sunny-campaign success case.
   For the reviewed 03:00→17:00 window, gross P90 `34.96 kWh` becomes
   `22.53 kWh` after the live median profile. At `32.00 kWh` headroom the gate
   leaves `9.47 kWh` and starts the 4 kWh lot; at `21.52 kWh` headroom it
   reserves the full headroom and correctly blocks.
3. **P1-2 / anchor domain:** the hard anchor now validates
   `total_integrated_stored_gain_kwh`, including solar co-charge, while the raw
   `grid_share` integral independently proves and owns campaign energy/cost.
   Total gain can neither manufacture grid attribution nor cause a valid grid
   lot to fail merely because solar co-charged.
4. **P1-3 / measured lot:** added a named `0.050 kWh` shortfall tolerance.
   Below `3.950` blocks; `3.950–3.999` books actual measured `B/C/D/F`; larger
   natural charges attribute and prorate only their first `4.000 kWh`, leaving
   overdelivery to the ordinary tranche ledger.
5. **P1-4 / budget feasibility:** campaign start now requires the larger
   variant's exact held sale duration plus a five-minute margin to fit the live
   buy-day budget. A future assumption is rechecked at the actual buy tick;
   failure is `sell_budget_blocked` before any campaign starts.
6. Folded in all three P2 clarifications: the all-day anchor-gap P90 is named as
   a deliberate conservative overestimate of active-charge cadence; pre-bridge
   soak is explicitly buy/plan-only and sell-side evidence must be recollected
   after the dependency lands; `cash_exposure_blocked` is documented as dormant
   at the live 20 c/kWh buy ceiling and active only as a future-change backstop.
7. Updated the cumulative response matrix, independent v4 review prompt,
   `START_HERE.md` and `CURRENT_STATE.md` in both trees. No earlier review was
   overwritten.

## Files touched

Local repository:

- `docs/brain_v4/paired-carry-shadow-design-20260805.md`
- `config/docs/brain_v4/paired-carry-shadow-design-20260805.md`
- `docs/START_HERE.md`
- `config/docs/START_HERE.md`
- `docs/brain_v4/CURRENT_STATE.md`
- `config/docs/brain_v4/CURRENT_STATE.md`
- `config/docs/session_logs/20260806_183001_aest__session_log__paired_carry_design_v4_review_fixes.md`

Live host:

- `/config/docs/brain_v4/paired-carry-shadow-design-20260805.md`
- `/config/docs/START_HERE.md`
- `/config/docs/brain_v4/CURRENT_STATE.md`
- `/config/docs/session_logs/20260806_183001_aest__session_log__paired_carry_design_v4_review_fixes.md`

Remote pre-change backups:

- `/config/docs/START_HERE.md.bak_pre_paired_carry_v4_20260806_170624`
- `/config/docs/brain_v4/CURRENT_STATE.md.bak_pre_paired_carry_v4_20260806_170624`
- `/config/docs/brain_v4/paired-carry-shadow-design-20260805.md.bak_pre_v4_20260806_170624`

## Validation evidence

- Canonical/mirror `cmp`: passed for the design, `START_HERE.md` and
  `CURRENT_STATE.md`.
- Markdown fence count in the revised design: 52 in each copy (balanced).
- Read-only live solar/load check: the Step-3 sensor reported
  `ev_subtracted=true`, `ratio_ok=true`, `samples_min=6`, all 24 median-hour
  buckets. Literal live Solcast P90 rows over the reviewed window netted to
  `22.52685 kWh` using that profile.
- Pass/block fixture independently recomputed: `32.00 - 22.53 = 9.47 kWh`
  (4 kWh lot starts); `21.52 - min(21.52, 22.53) = 0` (blocks).
- Lot boundary fixture independently recomputed: `3.949` blocks; `3.950` books
  `3.950`; `4.021` books `4.000` and reports `0.021` ordinary overdelivery.
- `python3 config/scripts/brain4_documentation_audit.py`: PASS (63 active
  helpers; 218 documented exact entities).
- `git diff --check` on all six documentation paths: pass.
- Local/live SHA-256 equality:
  - `START_HERE.md`: `b6e1c4c3796de70f346f0b8922164967dcae4be363a56e805c3815c834579a76`
  - `CURRENT_STATE.md`: `5c1a914852cd134fc8b39a31b6eaefd7d7ecfa2546120893ff2a5e12e9dbbbe2`
  - paired-carry design: `b0504f4b6d59b587298088c7f1b7a6ee4fb9c897d9f83121df1f903a7b55a2ac`
- Executable/live-controller delta: none; no HA configuration validation or
  reload was required for documentation-only files.

## Outcome

**PASS_WITH_NOTES.** The requested v3-review fixes are written, mirrored,
published and validated. This is readiness for independent v4 design re-review
only, not authorization to build the shadow or trade.

## Next actions

1. Run the immutable independent v4 re-review prompt in revised §17.
2. Do not implement the engine/package/entities unless that review returns
   `PASS` or `PASS_WITH_NOTES` and Rich explicitly authorises the isolated build.
3. Keep the redesigned bridge as a hard `would_sell` dependency and treat any
   pre-bridge soak as buy-side/plan-only evidence.
4. Investigate the separate 2026-07-30 Force Charge flapping incident in a
   separately authorised/read-only diagnostic session; do not conflate it with
   paired-carry design evidence.
