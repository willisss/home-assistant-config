# Independent adversarial implementation review — paired-carry engine and replay

**Reviewing:** commit `67e98b7` (`feat(brain4): build paired carry engine and replay`), marker `lilac-wombat-protractor-8273`
**Artifacts under review:**
- `config/scripts/brain4_carry_engine.py` (1196 lines)
- `config/scripts/test_brain4_carry_engine.py` (574 lines)
- `scripts/brain4_carry_replay.py` (733 lines)
- `docs/brain_v4/paired-carry-engine-implementation-20260806.md`

**Contract:** `paired-carry-shadow-design-20260805.md` (v5) with closeout `PASS` at `d6a74fa`
**Pre-build screen:** `paired-carry-grid-attributed-volume-screen-20260806.md` (`dff9638`)
**Review date:** 2026-08-07
**AI-WRITE-SYNC:** `basalt-heron-quadrant-5169`
**Predecessor marker observed:** `lilac-wombat-protractor-8273` (commit `67e98b7` trailer and its session log)

## Verdict

**PASS_WITH_NOTES** — for the implementation only.

Findings: **0 × P0, 2 × P1, 6 × P2.**

The pure engine faithfully implements the approved accounting contract, and I
reproduced every published economic and measurement figure independently from
raw Recorder data. The replay's *observed* branch is sound and its headline
numbers are correct. The *causal* branch is genuinely fail-closed, but the
machinery behind it does not do what its name and published fields claim, and
one fixture asserts a tautology instead of the property it is named for.

This is not authorization to build a package. Both P1s must close first, and
P1-1 must close before the 30-day causal gate can ever be opened.

The implementation's one self-declared open item — the 44-versus-46 solar-stage
discrepancy — is **resolved below, in the implementation's favour**.

---

## What I verified independently, not on assertion

| Claim | Method | Result |
|---|---|---|
| 123 assertions, 0 failures | ran the suite | **confirmed** (28 fixtures, 123 assertions) |
| 925/925 buy and sell archive snapshots | re-queried `amber_forecast_archive` to the frozen cutoff | **confirmed** |
| 648 cheap → 641 de-duplicated → 100 price candidates | re-ran `observed_price_candidates` + `deduplicate_buy_legs` on the real archive | **confirmed exactly** |
| Archive timestamps are UTC-naive | checked the writer's `UTC_TIMESTAMP()` and reproduced the join | **confirmed**; the `6a15d54` correction is right |
| Two 29 Jul volume successes at 4.3992 / 4.3993 kWh | re-integrated raw `fox_grid_consumption` / `fox_battery_charge` / `amber_general_price` with independent LOCF | **confirmed to 4 dp**; 96 and 92 valid segments, 0 gaps, 0 minutes above 20 c |
| Booked `B` = 4.0000, `C` = $0.1200, overdelivery 0.3992/0.3993 | re-ran `book_measured_delivery` | **confirmed**; proration exact at 3 c/kWh |
| Sale-funded 1.1280 / 2.3920 / $0.0000 and profit-carry 1.3271 / 2.1929 / $0.0398 | re-ran `evaluate_views` | **confirmed to 4 dp** |
| Canonical 4 kWh @ 5 c → 15 c fixture | re-derived from §2.5 algebra | **confirmed**: 2.0373 / 1.4827 / $0.0000 and 2.5467 / 0.9733 / $0.0764 |
| Engine `grid_share` equals the screen's attribution | algebra | **equivalent**: `clamp(g/c,0,1)·c ≡ min(g,c)` for `g,c ≥ 0`, `c > 0` |
| Replay constants match live helpers | read all eight `input_number` states | **confirmed**: buy limit 0.20, RTE 0.88, friction 0.03, spread 0.03, charge/discharge 9.9, forecast max age 180 |
| Isolation | live host, entity registry, packages, `/tmp`, commit paths | **confirmed** (see below) |

**Isolation is complete.** `/config/scripts/brain4_carry_engine.py`,
`brain4_carry_shadow.py`, `/config/brain4_carry_shadow_state.json` and
`/config/packages/brain4_carry_shadows.yaml` are all absent from the live host;
no entity matching `carry` exists; no `/tmp` leftovers remain; no package or
automation references the engine; the commit touches no `.yaml`, no package, no
`*PROTOCOL*` and no `*CHECKLIST*` file; and the canonical/mirror implementation
report is md5-identical. `would_sell` is never assigned `True` anywhere in the
engine. The causal branch appends
`amber_archive_missing_exact_start_end_duration` **unconditionally**, so it
cannot open on data alone.

---

## Resolved: the 44-versus-46 solar-stage discrepancy

The implementation report flags this as an unexplained open item and warns "do
not tune a threshold merely to reproduce 46". The warning is correct; the reason
is the reverse of what the report feared.

I re-ran the executable solar stage over all 100 price candidates against the
real 15,744-row solar archive. Exactly two candidates fail with
`state != "valid"`, both for reason **`solar_snapshot_stale`**:

| Candidate | Forecast age at planned buy end | Gate |
|---|---:|---:|
| `buy-20260805T135628Z` | 485.0 min | 180 min |
| `buy-20260805T155634Z` | 605.1 min | 180 min |

Both are late-evening 5 August candidates whose newest archived P90 curve was
8.1 and 10.1 hours old. The ad-hoc screen applied **no freshness gate**; design
§7.1 requires one (`last_updated` no older than `brain4_forecast_max_age_min`,
live value confirmed 180). The two screens converge to 43 because those same two
windows were among the three the ad-hoc screen killed later at the buy-leg price
recheck — the difference is purely *which stage* rejects them.

**44 is the correct executable count. 46 was missing a design-mandated gate.**
Nothing should be tuned. The report should record this resolution and stop
treating 46 as a target.

Two secondary notes on the same gate, both conservative and both undeclared:
freshness is measured from `planned_buy_end` rather than the decision tick, and
`curve_snapshot` takes the **oldest** contributing row so a fresh slot cannot
launder a stale one. Both are defensible; neither is stated in the report.

---

## P1 findings

### P1-1 — `decision_robustness` never propagates the plan; the causal branch's own machinery is a no-op, and fixture 27 asserts a tautology

`brain4_carry_engine.py:1165` runs, for every scenario:

```python
propagation = propagator(intervals=physical_inputs, **propagator_kwargs)
```

The re-planned schedule from `planners[name]()` is read into `plan` and then
**discarded**. It never reaches `propagate_physical`, which takes campaign
charge/export from `row["campaign_grid_charge_kw"]` / `row["campaign_export_kw"]`
on the interval rows — fields the propagation call cannot supply because
`physical_inputs` is the shared recorded load/PV series.

Design §13.2 requires the opposite: "re-run the complete campaign decision and
schedule selection for each, **then propagate each selected schedule** through
the same recorded raw load/PV physical branch". Holding the *physics* fixed is
correct; holding the *decision* fixed defeats the measurement.

Demonstrated: three scenarios whose plans are full-power export, nothing, and
full-power charge produce byte-identical branches.

```
central       final_stored= 19.71590909090909   residual_export= 0.0
p10_residual  final_stored= 19.71590909090909   residual_export= 0.0
p90_residual  final_stored= 19.71590909090909   residual_export= 0.0
```

Two consequences:

- `decision_robustness_profit_range_aud` is the min/max of the planners' own
  `modelled_profit_aud`. It is a **decision-model** spread published under a name
  that implies a propagated counterfactual outcome. That is precisely the causal
  overclaim §13.2 and the v5 closeout exist to prevent.
- `physical_inputs_shared` cannot ever be `False`. `physical_identity =
  id(physical_inputs)` is assigned to all three results, so
  `len({...}) == 1` is true by construction.

**Fixture 27 is false-green.** Its planners return bare
`{"modelled_profit_aud": x}` with no schedule at all, so there is nothing to
propagate even in principle; it then asserts the hand-fed range `[0.05, 0.10]`
and the tautology. A correct fixture must give the three scenarios *different
schedules* and assert that the propagated stored-energy traces differ while the
`load_kw`/`pv_kw` inputs are identical.

Currently latent — the replay hard-fails the causal branch and publishes
`decision_robustness_scenarios: null`. But this is the one defect that must not
survive to the day the 30-day gate opens.

**Fix:** merge each scenario's selected schedule into a per-scenario copy of the
recorded intervals before propagating; derive the published range from the
propagated results, not the planners; replace the identity tautology with an
assertion that the exogenous `load_kw`/`pv_kw` columns are equal across
scenarios; rewrite fixture 27 to discriminate.

### P1-2 — §9's buy-day pinning and three of four anti-churn controls are absent, and the report claims fixture coverage for one of them

`REENTRY_REFRACTORY_MIN`, `HYSTERESIS_MIN` and `EXIT_PRICE_MARGIN` are declared
at `brain4_carry_engine.py:48-50` and **referenced nowhere else** in the engine,
the tests, or the replay. Only `MIN_HOLD_MIN` is implemented, in
`held_schedule`. Design §9 names all four as inherited ranked-engine controls.

More consequentially, `campaign_budget()` takes no date and nothing anywhere
freezes `campaign_budget_day` to the buy-start date in `Australia/Brisbane`. The
engine has no concept of a buy day at all; the caller is trusted to hand in
correctly scoped `ordinary_minutes_on_buy_day`. §9 requires the pin explicitly,
along with "local midnight does not reset or replace the campaign budget" and
"ordinary ranked minutes on the next day do not grant it new minutes".

The implementation report claims the fixtures cover "buy-day budget clipping,
**no midnight reset**, schedule hold and immediate safety exit". Fixture 18
contains no date, no midnight crossing, and no refractory or hysteresis
assertion. "No midnight reset" holds only because no day concept exists to
reset — that is absence, not evidence. Design fixture 18 explicitly requires:
"A Brisbane-local-midnight campaign retains its buy-day remainder, receives no
reset, clips the last interval exactly and ends `budget_exhausted` at zero."

**Fix:** add `campaign_budget_day` pinned to the Brisbane buy date and carry it
through budget accounting; implement refractory and hysteresis or record in the
design that they are deferred; extend fixture 18 across a Brisbane midnight;
correct the report's coverage claim.

---

## P2 findings

- **P2-3 — the replay implements 5 of the design's 11 attrition reasons.** It
  calls only six engine functions (`archive_utc_naive`, `measure_buy_segments`,
  `book_measured_delivery`, `solar_reservation`, `evaluate_views`,
  `validate_funnel`, plus `cluster_events`). `plan_fixed_lot`,
  `confirm_measurement`, `build_taper_table`/`taper_cap_for_soc`,
  `campaign_budget`, `clip_schedule_to_budget`, `held_schedule`,
  `reserve_check`, `ledger_reconciliation`, `legacy_bridge_diagnostic`,
  `bound_campaign_inventory`, `restore_campaign` and `propagate_physical` are
  never exercised against real data. §13.3 requires taper, cash, sell-budget,
  anchor-reconciliation and anchor-timeout attrition; all five are structurally
  unreachable. The funnel is lossless in the ID sense but is not the full
  executable funnel, so "44 → 43 → 2" is an **upper bound** on survival.
  Relatedly, `BUY_DURATION_MIN` fixes every buy leg at flat 9.9 kW regardless of
  starting SoC, which §7.2 forbids for the live engine; the screen calls this a
  proxy, the implementation report does not.
- **P2-4 — the observed branch synthesizes 30-minute sell rows, which the causal
  branch refuses to do.** `scripts/brain4_carry_replay.py:638` builds
  `end_time = sell["timestamp"] + 30 min` from an archive *snapshot* timestamp,
  while the harness docstring and causal reason #3 state it "will not silently
  assume every archived row lasts 30 minutes". Non-binding on the two reported
  events (4.95 kWh cap versus 1.33 kWh needed), but undisclosed in the branch
  that produced the published economics.
- **P2-5 — the Step-3 load profile is future data for every candidate.** One
  profile is built at `--load-profile-as-of-aest 2026-08-06 18:39:59` from the
  trailing 7 days and applied to candidates from 18 July onward; for most, the
  entire fitting window lies in their future. Tolerable in a branch labelled
  perfect foresight, but the stage is named "executable", and `causal_reasons`
  lists four gaps without this one. Closing those four would open a gate that is
  still non-causal — and would then land on P1-1.
- **P2-6 — latent funnel-population hazard from two independent
  de-duplications.** `deduplicate_buy_legs` runs separately over
  `cheap_source_rows` and `price_source_rows`, so the survivor sets need not
  nest: a price-eligible event can be stamped `terminal_reason: "price"` while a
  different eligible ID appears in `price_candidate_count` with no funnel row at
  all. `validate_funnel` cannot detect this — it reconciles only against `cheap`.
  **I verified this does not bite on the current data** (0 missing, 0
  misclassified; my reproduction returns exactly 925/648/641/100). Demonstrated
  synthetically only. It should still be closed, because the funnel's
  losslessness guarantee does not cover it.
- **P2-7 — `would_buy: true` on states that cannot meet the objective.**
  `no_later_sell_candidate` (line 388) and `uneconomic` (line 436) both set it.
  §4 says "do not acquire a lot whose own held objective cannot fit". Diagnostic
  only, with no actuator, but it is the one fail-open direction in an otherwise
  uniformly fail-closed engine.
- **P2-8 — replay parameters are pinned as module constants and never
  published.** `BUY_LIMIT`, `RTE`, `FRICTION`, `PROFIT_SPREAD`, `CHARGE_KW`,
  `DISCHARGE_KW` are hardcoded. All match the live helpers today (verified), but
  the output JSON records none of them, so a published result cannot be
  reproduced or invalidated after a helper change — and §4 explicitly
  anticipates the buy-limit helper being raised. Separately,
  `sensor.brain4_fast_soc_pct` is fetched, gated on for non-emptiness and parser
  errors, indexed into an unused `fast_soc_ts`, and then never used in any
  calculation; §3.2 names `sensor.brain4_fast_soc_kwh`. Dead input that can
  still fail a run.

---

## Things the implementation got right that it did not have to

- **The strict/tolerant tolerance split is correct and deliberate.**
  `plan_fixed_lot` refuses to let a prospective 3.999 kWh physical cap borrow
  `ENERGY_TOL`, and refuses to let the $1.00 exposure ceiling borrow `CASH_TOL`,
  with comments explaining why. Both are the conservative reading; neither was
  forced by the design text.
- **Partial overlaps fail closed even when prices agree.** `normalise_intervals`
  rejects equal-price partial overlaps as `partial_redundant` rather than
  treating apparent redundancy as harmless, which is the only way to stop the
  same physical minutes being sold twice.
- **The anchor is compared with total gain, never with grid-attributed gain,**
  and `anchor_compares_total_not_grid_attributed: true` is published — the exact
  v3 P1-2 separation, made visible in the output rather than implied.
- **The replay's causal refusal is unconditional, not data-dependent.** It would
  have been easy to make reason #3 conditional and let a future schema change
  quietly open the gate.

---

## Required before any package build

1. Close **P1-1**: propagate each scenario's schedule, derive the range from the
   propagation, and rewrite fixture 27 to discriminate.
2. Close **P1-2**: pin the Brisbane buy day, and either implement refractory and
   hysteresis or record their deferral in the design; correct the report's
   fixture-coverage claim.
3. Record the **44-versus-46 resolution** in the implementation report and
   remove 46 as a reference point.
4. Address the P2s or accept them explicitly in writing.
5. The three preconditions the v5 closeout already named remain outstanding and
   are untouched by this review: the bridge redesign as a hard sell-path
   dependency, the 30-day causal evidence gate, and Rich's explicit approval.

## Validation performed by this review

- Commit `67e98b7` inspected by path before any write: no `.yaml`, package,
  automation, `*PROTOCOL*` or `*CHECKLIST*` file touched.
- Predecessor marker `lilac-wombat-protractor-8273` observed and reported;
  new marker `basalt-heron-quadrant-5169` verified absent from the worktree and
  from all commit history before the first write.
- Fixture suite executed locally: 28 fixtures, 123 assertions, 0 failures.
- All Recorder and archive access `SELECT`-only, from the local repository over
  SSH. No file was written to the live host, no entity created, no service
  called, no package, helper, automation, actuator or controller changed. No
  shadow was implemented or deployed.
