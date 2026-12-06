# Session Log — Paired-carry design v2 review fixes

**AI-WRITE-SYNC:** `indigo-ibis-keystone-6384`

**Timestamp (AEST):** 2026-08-06 15:54:32
**Host/context:** local repository `/Users/rich/HomeAssistant` on `main`; live Home Assistant host `ha` (`192.168.1.9`)
**Previous marker observed:** `ochre-goshawk-tandem-7412` from `/config/docs/session_logs/20260806_143000_aest__session_log__paired_carry_shadow_design_review.md`, matching commit `ada701e41446193ddcc10ec5c12755160d616d15`

## Scope

Revise the paired-carry design contract to address every finding in the immutable independent review (`FAIL`, 3 P0 / 7 P1 / 6 P2). Documentation only. No engine, package, helper, sensor, automation, service call, dashboard action, decision consumer, reload, actuator or live controller behaviour was created or changed.

## Session Sync Checklist

- **A) Repository identity:** `/Users/rich/HomeAssistant`, Git worktree, `origin git@github.com:willisss/home-assistant-workspace.git`, branch `main`, starting HEAD `ada701e41446193ddcc10ec5c12755160d616d15`. Pass.
- **B) Canonical docs:** all eight required protocol/current-state/handoff files present. Pass.
- **C) Protocol signature:** HEAD and newest remote session log both carried `ochre-goshawk-tandem-7412`; observed marker and new unused marker `indigo-ibis-keystone-6384` were reported before the first write; README protocol links present. Pass.
- **D) Remote logging path:** `/config/docs/session_logs/` present; latest five listed; newest was the paired-carry design review. Pass.
- **E) Live baseline:** controller armed `on`; shadow mode `off`; v2 automation absent; data fresh `True`; decision `Self Use`; bridge `SURPLUS`; overnight required `9.73 kWh`; EV effective current `0 A`; export curtailment `off`; export limit `30000 W`; friction `0.03`; solar haircut `25%`. Pass.
- Full `scripts/sync-ha-down.sh` was deliberately not run because it uses `rsync --delete` and the worktree contains pre-existing unrelated modifications/untracked files. Live predecessor log, review/design hashes, exact source entities and document destinations were instead verified directly read-only against the live host. No unrelated path was changed or staged.

## Review fixes written

1. **P0-1:** added a finite sell-price filter `sell_price - friction - spread > EPS_PRICE` before any division/accumulation; raw quantity is tested before its feasible floating-point bound; negative, zero, singular and variant-boundary fixtures are mandatory.
2. **P0-2:** removed retained-energy maximization and valuation. V1 uses a fixed maximum 1.000 kWh AC-import reference lot with 0.250 kWh minimum; any larger position requires a separate review.
3. **P0-3:** made the redesigned refill-opportunity/bridge contract a promotion dependency. Interim shadow-only sales additionally require fresh data, `SURPLUS`, selector `earliest eligible`, numeric current and projected combined gaps both `<= -1.5 kWh`, and protected stored floor. Capped/no-slot/invalid blocks.
4. Led with the exact incumbent break-even equivalence using observed campaign cost; separated AC, stored, export-equivalent and ledger conventions.
5. Replaced the export-only friction omission with one full-cycle allowance over all campaign deliverable energy and renamed the first view `sale_funds_purchase`.
6. Named exact raw energy/price/SoC/load/PV sources, their relevant biases and failure directions; reused the incumbent `grid_share`; required a post-buy raw SoC anchor.
7. Defined campaign-to-tranche reconciliation in the ledger's own stored-cost convention and required per-slot prospective `sellable_kwh()` evaluation rather than applying current-price capacity to future slots.
8. Inherited ranked-engine hold, refractory, hysteresis, exit margin and shared day-anchored sell-minute budget.
9. Defined a no-token dedicated solar integral from `/config/solcast_solar/solcast.json`, explicitly handling its historical rows, site grouping, 30-minute contract and freshness; replay uses the solar archive `SELECT`-only. The uncalibrated solar-sufficiency shadow and stringified snapshot attribute are excluded.
10. Defined an empirical P10 charge-taper table by 5%-SoC bin; insufficient samples fail closed.
11. Defined an explicit <=24 h counterfactual branch with raw load/PV, physical dispatch equations and P10/P90 sensitivity; later recorded SoC is not reused.
12. Converted replay/soak evidence to explicit opportunity events and 48-hour-separated clusters; live soak requires five confirmed campaigns over two clusters plus three no-candidate days.
13. Added exhaustive states, exact cash/energy/anchor tolerances, 24 required fixtures and a finding-by-finding closure matrix.
14. Added a new independent re-review prompt. No shadow implementation is authorized before it passes.

## Files touched

Local repository:

- `docs/brain_v4/paired-carry-shadow-design-20260805.md`
- `config/docs/brain_v4/paired-carry-shadow-design-20260805.md`
- `docs/START_HERE.md`
- `config/docs/START_HERE.md`
- `docs/brain_v4/CURRENT_STATE.md`
- `config/docs/brain_v4/CURRENT_STATE.md`
- `config/docs/session_logs/20260806_155432_aest__session_log__paired_carry_design_v2_review_fixes.md`

Live host:

- `/config/docs/brain_v4/paired-carry-shadow-design-20260805.md`
- `/config/docs/START_HERE.md`
- `/config/docs/brain_v4/CURRENT_STATE.md`
- `/config/docs/session_logs/20260806_155432_aest__session_log__paired_carry_design_v2_review_fixes.md`

Remote pre-change backups:

- `/config/docs/START_HERE.md.bak_pre_paired_carry_v2_20260806_155337`
- `/config/docs/brain_v4/CURRENT_STATE.md.bak_pre_paired_carry_v2_20260806_155337`
- `/config/docs/brain_v4/paired-carry-shadow-design-20260805.md.bak_pre_v2_20260806_155337`

## Validation evidence

- Canonical/mirror `cmp`: passed for all three documentation pairs.
- Markdown fence count in revised design: 44 (balanced).
- Formula recheck for 1 kWh at 5 c, RTE 0.88, friction 3 c, sell 15 c: deliverable `0.88 kWh`; friction `$0.0264`; sale-funded sale `0.5093 kWh`, retained `0.3707`; profit sale `0.6367 kWh`, retained `0.2433`, profit `$0.0191`; full-delivery bars `8.6818 c` / `11.6818 c`.
- Exact live sources named by the design exist/read: raw Fox grid/battery/load/SoC, Amber exact 5-minute current intervals, ledger, sell floor, grid/charge/discharge caps and Solcast file.
- Live Solcast file schema verified: `last_updated` present, one site, forecast rows with `period_start`; file contains historical rows, now explicitly filtered by the design.
- Live bridge evidence during validation: `SURPLUS`, combined gap `-7.92 kWh`, selector `earliest eligible`.
- Local/live SHA-256 equality:
  - `START_HERE.md`: `3c590b3de018b222c8daac9da79c9ef51543fa9c3fbf7db6cbadb368798a972d`
  - `CURRENT_STATE.md`: `3d2a68267d2e3d3169663d28f756b177b86ed98a37cf685be4c9fcf92505cd33`
  - paired-carry design: `46b6fe10808a4dc2e019464cfa5f01ee9c27e2c01604461f6ccc41f579ad1f28`
- `python3 config/scripts/brain4_documentation_audit.py`: PASS (63 active helpers; 218 documented exact entities).
- `git diff --check` on all six documentation paths: pass.
- Executable/live controller delta: none; no HA configuration validation/reload was required for documentation-only files.

## Command failures and recovery

1. The first large `apply_patch` add failed verification because one added line lacked the patch `+` prefix. The patch made no add-file write; it was corrected and reapplied successfully.
2. The first live-attribute SSH command had conflicting nested quote characters and failed at shell parse. It was rerun with corrected quoting and returned all requested attributes.
3. A compact parity loop assumed shell word splitting that zsh disables by default and exited before its grep. The three byte-parity checks were rerun explicitly and passed.
4. The first Solcast `jq` schema command also had nested-quote glob parsing. It was replaced by a simpler quoted expression and succeeded.

## Outcome

**PASS_WITH_NOTES.** The requested design fixes are written, mirrored, published and validated. All predecessor findings have explicit contract dispositions. This is readiness for independent design re-review only, not readiness to implement or trade.

## Next actions

1. Run the independent re-review prompt in revised §17 and record a new immutable verdict.
2. Do not implement the engine/package/entities unless that re-review returns `PASS` or `PASS_WITH_NOTES` and Rich explicitly authorizes the isolated shadow build.
3. Do not promote any carry consumer until the bridge redesign separately lands and passes its gates.
