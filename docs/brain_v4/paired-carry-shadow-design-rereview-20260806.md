# Independent re-review — paired-carry shadows design v2

**Reviewing:** `docs/brain_v4/paired-carry-shadow-design-20260805.md` as revised under `indigo-ibis-keystone-6384` (commit `4c9d8e8`)
**Predecessor review (immutable):** `docs/brain_v4/paired-carry-shadow-design-review-20260805.md` (`ada701e`) — `FAIL`, 3 P0 / 7 P1 / 6 P2
**Re-review date:** 2026-08-06
**AI-WRITE-SYNC:** `verdant-pangolin-sextant-2951`
**Predecessor marker observed:** `indigo-ibis-keystone-6384` (commit `4c9d8e8` trailer and its session log)

## Verdict

**FAIL** — for the design contract only. Do not begin implementation.

This is a materially different FAIL from the last one, and the distinction
matters. **All sixteen v1 findings are genuinely closed.** I re-derived §2 from
first principles and it is correct; the domain separation, the anti-churn
inheritance, the replay branch and the event/cluster definitions are all sound.
The architecture is accepted.

Two **new** P0s block, and both were *introduced by the fixes themselves*:

- The fix for v1-P0-2 (shrink the position to a fixed 1 kWh lot) pushed the lot
  **below the noise floor of the instruments this document itself names**, so the
  buy-confirmation invariant — the load-bearing guard of the whole design —
  cannot discriminate a real buy from no buy.
- The fix for v1-P2-16 (dedicated solar integral) applies
  `brain4_solar_haircut_pct` **in the anti-protective direction**, so the gate
  designed to stop grid buys crowding out solar makes them *larger*.

Both are narrow and mechanical. Neither requires re-architecting. A third
revision fixing them should return `PASS` or `PASS_WITH_NOTES`.

New findings: **2 × P0, 4 × P1, 5 × P2.** Residual v1 findings: **none**.

---

## Verification of the §16 closure matrix

Every row checked against source. Result: **16 of 16 substantively closed**, with
two closures introducing new defects (noted below and carried as this round's
P0s).

| v1 finding | Closure claim | Verified |
|---|---|---|
| P0-1 singular formula | §2.4 pre-division filter | **Closed.** Filter is `p_s − f − m > EPS`; division is `(C+F)/(p_s − m)`. The filter is *strictly stronger* than the denominator needs, so the denominator is provably positive. Negative buy price is caught by `objective_already_met`. |
| P0-2 degenerate maximizer | §4 fixed 1 kWh lot | **Closed** — no ranking on retained energy, `retained_value_aud: null`, `retained_value_booked: false`, explicit ban on selecting `uncapped_feasible_buy_kwh`. **Introduces this round's P0-1.** |
| P0-3 unsound bridge | §8 dependency + interim gate | **Closed in substance.** Ordering dependency is explicit; the interim gate is numeric and fails closed. Sign convention verified correct against live. Residual binding defect → P1-3. |
| P1-4 hidden equivalence | §2.3 | **Closed.** Re-derived independently; correct. |
| P1-5 mixed domains | §§3.1, 5.3 | **Closed.** §5.3 now compares stored-to-stored throughout; fixture 11 asserts it. |
| P1-6 export-only friction | §§2.2, 2.5 | **Closed.** `F = D·f` booked once per campaign. |
| P1-7 unnamed sources | §§3.2–3.3 | **Closed in intent**, defective in one row → P1-4. |
| P1-8 no anti-churn | §9 | **Closed**, one gap at day rollover → P1-5. |
| P1-9 replay branch | §13.2 | **Closed.** Branch dispatch is explicit and the residual-accounting rule is correct. Band semantics nit → P1-6. |
| P1-10 day-counted evidence | §§13.3–14 | **Closed.** Cluster definition (48 h gap) and event de-duplication are precise. |
| P2-11 `sqrt(rte)` | §5.3 | **Closed.** All loss at discharge; fixture 24. |
| P2-12 states | §10 | **Closed.** `expired`, `objective_already_met` and dependency states present. |
| P2-13 tolerances | §2.1 | **Closed.** |
| P2-14 taper | §7.2 | **Closed.** P10-by-SoC-bin with a minimum sample gate. |
| P2-15 ledger reconciliation | §5.4 | **Closed**, and better than asked — it correctly refuses to substitute `C/D` for the ledger's stored-cost convention. |
| P2-16 solar source | §7.1 | **Closed as to source**, but the integral's direction is wrong → this round's P0-2. |

Independent arithmetic check of §2.5: `F = 0.88 × 0.03 = $0.0264`;
sale-funded `S = 0.0764/0.15 = 0.50933`, modelled profit `$0.0000`;
profit-carry `S = 0.0764/0.12 = 0.63667`, modelled profit
`0.63667 × 0.03 = $0.0191`. All correct, and the minimum-`S` formula is exactly
the solution of the stated objective. §2.3's equivalence
`p_s >= C/D + f + m` follows correctly from `D(p_s − m) >= C + F` with
`F/D = f`.

---

## P0 findings

### P0-1 — The buy-confirmation contract cannot discriminate at the chosen lot size; the design's load-bearing invariant is unmeetable

§5.1's invariant — no `would_sell` without a confirmed buy — is the guard the
entire design rests on. §3.3 implements it, and §4 fixes the lot at
`MAX = 1.000 kWh`, `MIN = 0.250 kWh` (§4:287–288). Measured against the live
instruments the document itself names in §3.2, that contract does not work.

**Evidence, all measured live today:**

| Quantity | Measured | Source |
|---|---|---|
| `sensor.fox_battery_soc` resolution | **integer %**, 0 of 171 states in 3 days carried a decimal | Recorder |
| → energy quantum | **0.4032 kWh** (1% × 40.32) | derived |
| `ANCHOR_RECONCILE_TOL` (§3.3:274) | **0.750 kWh** | design |
| Lot range (§4:287–288) | **0.250 – 1.000 kWh** | design |
| `sensor.brain4_fast_soc_kwh` bias | ~276 W ⇒ **~0.276 kWh per hour of integration** | §3.2:241, design's own note |
| SoC anchor gaps, 7 days (420 samples) | mean **23.8 min**, max **178 min**, **35.2% exceed 30 min** | Recorder |
| §3.3:273 required anchor window | **30 minutes** | design |

Three independent failures follow:

1. **The tolerance exceeds the signal.** At the minimum lot the expected stored
   gain is ~0.25 kWh against a 0.750 kWh reconciliation tolerance — the check
   passes whether the buy happened or not. At the maximum lot it is ~0.94 kWh
   against 0.750 kWh. Across the entire permitted range, §3.3 condition 4 cannot
   distinguish a fully executed buy from no buy at all. A confirmation gate that
   cannot fail is not a confirmation gate.
2. **The integrator noise is the same size as the lot.** The design correctly
   documents that `brain4_fast_soc_kwh` inherits the ~276 W bias and "is not an
   independent meter" (§3.2:241) — then sizes the campaign at 1 kWh, i.e. about
   3.6 hours of that bias. The two statements cannot both stand.
3. **The anchor usually will not arrive in time.** §3.3:273 requires a raw SoC
   anchor within 30 minutes of the buy; 35.2% of real inter-anchor gaps exceed
   30 minutes and the worst is 178 minutes. A third or more of campaigns would
   sit in `buy_pending_confirmation` and expire unsold — which also makes §14's
   soak gate (≥ 5 confirmed campaigns across ≥ 2 clusters) unreachable, given
   that opportunities occur on only 8 of 20 days.

Note also §3.3:274–275 states 0.750 kWh is "about two 1%-SoC quanta"; two quanta
is 0.806 kWh. Minor, but this constant is load-bearing.

**Required change.** Decouple position size from caution — they were conflated.
The 1 kWh cap was chosen to kill the degenerate maximizer, but the thing that
actually needs bounding is **cash at risk**, and cheap energy makes that bound
trivially generous: 4 kWh at 5 c is $0.20. So:

- set the fixed lot from a **measurement** requirement — stored gain must span at
  least ~8 SoC quanta (≥ 3.2 kWh) so the anchor confirms to roughly ±10% — and
  bound exposure with an explicit `MAX_CAMPAIGN_CASH_AUD` instead of a kWh cap;
- keep the lot **fixed** (that is what closes v1-P0-2) and keep the ban on
  selecting `uncapped_feasible_buy_kwh`;
- derive `ANCHOR_RECONCILE_TOL` from the quantum and the integration window
  (e.g. `2 × 0.4032 + bias_kw × buy_hours`) rather than a flat constant, and
  require it to be **strictly less than** the minimum lot's expected stored gain
  — add a fixture that fails if it is not;
- replace the fixed 30-minute anchor window with a measured percentile (the p90
  gap, plus margin), and add an explicit `anchor_timeout` expiry reason so
  missed confirmations are visible rather than silent; and
- state in §14 that the soak proves accounting and frequency, not P&L.

### P0-2 — The solar haircut is applied in the anti-protective direction, and the percentile is never named

§7.1 exists to stop a cheap grid buy crowding out free solar. Its integral
(§7.1:446–454):

```text
reserved_solar_kwh = sum( max(0, pv_estimate_kw) * overlap_hours * (1 - haircut_pct/100) )
solar_adjusted_headroom_kwh = max(0, physical_buy_headroom_kwh - reserved_solar_kwh)
```

Reserved solar is **subtracted** from the permitted buy. Applying a 25% haircut
therefore *reduces* what is reserved, *increases* `solar_adjusted_headroom_kwh`,
and *increases* the grid buy — the opposite of the protection the section exists
to provide. Larger haircut ⇒ less solar protection.

`brain4_solar_haircut_pct` is conservative in its incumbent use, where a smaller
assumed solar yield means "charge more from grid". Here the sign is flipped and
the document reuses the knob without noting it. This is the same failure class
the project already recorded for `buy_limit` doing double duty, where tightening
a knob that reads as "be stricter" moved a dependent bar the wrong way.

The repository has already ruled on the narrower question: the existing
sufficiency engine tags itself
`weather_use="context-and-confidence-not-second-solcast-haircut"`
(`config/scripts/brain4_solar_sufficiency_shadow.py:711`) — i.e. do not stack a
second haircut on a Solcast figure.

**Compounding this, the percentile is unspecified.** §7.1:440 requires parsing
"numeric P10/P50/P90 values" but the formula uses a bare `pv_estimate_kw`, which
is also the literal P50 key name in the file. Verified live, the rows carry
`pv_estimate`, `pv_estimate10`, `pv_estimate90` — there is no `pv_estimate50` —
and the existing sufficiency script deliberately carries all three separately
(`brain4_solar_sufficiency_shadow.py:251–253`). The document does not say which
one enters the integral, and the choice moves the buy size directly.

**Required change:** reserve solar with an **upper** estimate — `pv_estimate90`,
or `pv_estimate` with the haircut applied as an *increase* — name the percentile
explicitly in the formula, and state the sign rule in one sentence ("this is the
only place in Brain4 where a larger assumed solar figure is the conservative
one"). Do not reuse `brain4_solar_haircut_pct` here without a differently named
wrapper. Extend fixture 16 to assert that **increasing** assumed solar cannot
increase the permitted buy.

---

## P1 findings

### P1-3 — The interim bridge gate cites a quantity that does not exist

§8.2:500–505 gates every proposed sale on `current_combined_bridge_gap_kwh` and
its projection. No such entity or attribute exists. Live there is
`sensor.brain4_bridge_gap_kwh` (state `−13.15`, attributes `raw_gap_kwh`
`−13.15` and `physical_charge_headroom_kwh`). "Combined" appears to anticipate
the redesign's `max(pre_refill_runway_gap, overnight_gap)`
(`bridge-coverage-redesign-plan-20260801.md` §2.2), which is not implemented.

Credit where due: the **sign convention is correct** — verified live, bridge
status `SURPLUS` with gap `−13.15`, so negative is surplus, and
`projected = current + stored_kwh_consumed_by_sale` correctly moves toward zero.
The `selector` attribute exists with the exact string `earliest eligible`
(§8.2:499 verified). The gate's structure is right; only its binding is loose.

**Required change:** bind to `sensor.brain4_bridge_gap_kwh` (state, or
`raw_gap_kwh` — say which and why), state explicitly that the combined
day/overnight maximum does not yet exist, and make the absence of the redesigned
contract a `bridge_dependency_blocked` condition rather than something an
implementer resolves by choosing a nearby sensor.

### P1-4 — The hard SoC anchor expression is dimensionally wrong and its entity is misnamed

§3.2:242 defines the anchor as "raw `sensor.fox_battery_soc` ×
`sensor.fox_bms_kwh_remaining`". Verified live: `fox_battery_soc = 47` (integer
percent) and `fox_bms_kwh_remaining = 40.32` — which is the battery **capacity**,
not remaining energy (2 states in 3 days, both 40.32; and 47% × 40.32 = 18.95 ≈
`brain4_fast_soc_kwh` 18.914). Taken literally the expression yields 1895 kWh; it
is missing `/100`.

**Required change:** write `fox_battery_soc / 100 × battery_capacity_kwh`, note
that `fox_bms_kwh_remaining` is a misleadingly named capacity constant, and add a
domain/units assertion (fixture 11 already exists — extend it to the anchor).

### P1-5 — The shared day-anchored sell budget is undefined across a campaign that crosses midnight

§5.2:336 lets a campaign live 24 hours from buy start. §9:523–525 shares the
ranked engine's **day-anchored** budget (`brain4_rank_sell_slots × 30`; live
`rank_sell_slots = 6` ⇒ 180 min/day), and §9:532 says "A campaign does not
receive a second sell budget" without saying what happens at local-day rollover.
Both readings are defective: if the campaign inherits the new day's budget the
sentence is violated; if it does not, a campaign started in the evening silently
loses the ability to sell at midnight with no state to explain it.

This is precisely the failure class the ranked engine already hit — its hard stop
had to be moved to `B`, not `B + 30`, after restart gaps overshot to 235 minutes
(`brain4_ranked_engine.py:70–79` and the surrounding budget logic).

**Required change:** state the rollover rule explicitly, pin the campaign's
budget to its **buy day** (or grant a campaign-scoped budget independent of the
ranked day budget), add a `budget_exhausted` reason distinct from
`expired`, and add a fixture for a campaign spanning local midnight.

### P1-6 — The replay sensitivity band measures decision robustness, not physical uncertainty, but is presented as if it were the latter

§13.2:654–655 propagates the central branch with **recorded** `fox_load_power`
and `pv_power_fox` — correct, since exogenous physics should use what actually
happened. §13.2:682–687 then derives lower/upper paths from "rolling P10/P90
residuals of the active load/solar forecast models". Perturbing a branch that
already uses the measured truth by *forecast* error does not bracket physical
uncertainty; the physical path is known. What the band can legitimately show is
how sensitive the *decision* was to forecast error at decision time.

**Required change:** state what the band means in one sentence, and derive it by
re-running the **decision** under perturbed forecasts while holding the physical
branch on recorded exogenous series — not by perturbing the physics. Label the
published field accordingly so it is not read as a confidence interval on profit.

---

## P2 findings

- **P2-7 — §2.4's eligibility filter is stronger than the multi-interval
  objective requires.** `p_s − f − m > EPS` is exactly the single-interval
  feasibility condition, but in the multi-interval accumulator an interval with
  `0 < p_s − m ≤ f` still contributes positively toward `C + F`. Excluding it can
  report `uneconomic` where a mixed portfolio would have met the objective. This
  fails **closed**, so it is safe — but say it is deliberate, or move the `− f`
  term to the aggregate feasibility pre-check.
- **P2-8 — Friction is booked on `D = B·r`, not on charge throughput `B`,**
  under-booking the charge-side wear by ~12% relative to the energy actually
  moved. Directionally far better than v1; state the choice.
- **P2-9 — Solcast key names.** §7.1:440 says "P10/P50/P90"; the file exposes
  `pv_estimate10`, `pv_estimate`, `pv_estimate90` (verified live — no
  `pv_estimate50`). Use the literal keys. Credit: §7.1:434–436's claim that the
  file retains history is **correct and important** — the live file holds 9,599
  rows back to 2026-01-31, so the overlap-clipping rule is load-bearing, not
  defensive boilerplate.
- **P2-10 — A 1 kWh lot cannot produce a meaningful P&L.** At the best margin in
  the v1 screen (19.6 c/kWh over the bar) a campaign nets about $0.019; five
  campaigns ≈ $0.10. That is fine for proving accounting and frequency, and §14
  is right that it confers no trading authority — but say so where the soak gate
  is defined so the result is not later quoted as a return. Largely dissolved if
  P0-1's lot resizing is adopted.
- **P2-11 — §16 reads as fully closed.** Update it to carry residual and newly
  introduced findings so the matrix does not become a stale "all green" record —
  the same failure mode the project recorded when docs went stale after entity
  deletions.

---

## What the revision gets right

Recorded so a third revision does not lose it:

- §2.3 leads with the incumbent break-even algebra and scopes the novelty to
  attribution and quantity, exactly as asked; the derivation is correct.
- §2.4's ordering — filter, then divide, then bound — is the right shape, and the
  explicit refusal to "hide the failure by clamping it to `D`" (§2.4:156–157) is
  a better answer than the review asked for.
- §5.4 correctly refuses to substitute `C/D` for the ledger's stored-cost
  convention, and correctly identifies that `sellable_kwh_now` must not be
  applied to future prices — closing the same defect the 31 July review found in
  `brain4_self_fund_shadow`.
- §13.2's residual rule ("Any power that cannot fit those bounds becomes residual
  grid import/export; it does not disappear") is the detail that makes the branch
  physically honest.
- §13.3's cluster definition is precise and testable (48-hour gap, de-duplicated
  events), and §13.3:713–714 correctly refuses to let a single-cluster window
  pass the evidence gate.
- The `sale_funds_purchase` rename, with `retained_value_aud: null` and
  `retained_value_booked: false` carried on the entity, puts the limitation on
  the number rather than only in the document.
- Every other entity cited in §§3.2, 5.3, 7 and 9 resolves live:
  `fox_grid_consumption`, `fox_battery_charge`, `brain4_fast_soc_kwh`,
  `fox_load_power`, `pv_power_fox`, `amber_general_price`, `amber_feed_in_price`,
  `fox_min_soc_on_grid`, `brain4_max_grid_draw_kw`, `brain4_grid_draw_kw`,
  `brain4_grid_cap_margin_kw`, `brain4_charge_kw`, `brain4_discharge_kw`,
  `brain4_forecast_max_age_min`, `brain4_rank_sell_slots`, the
  `brain4_solar_forecast_archive` table (15,840 rows) and
  `/config/solcast_solar/solcast.json`. One correction: `brain4_sell_floor_soc`
  is a **sensor** (live 30), not an `input_number` — and being dynamic, it is
  right that §5.3 recomputes the floor every tick.

---

## What would make this PASS

1. Resize the fixed lot from a measurement requirement, bound exposure by cash
   rather than kWh, derive the anchor tolerance from the quantum and integration
   window, and replace the 30-minute anchor window with a measured percentile
   plus an explicit `anchor_timeout`. *(P0-1)*
2. Reserve solar with an upper estimate, name the percentile in the formula, stop
   reusing `brain4_solar_haircut_pct` unwrapped, and add the monotonicity
   fixture. *(P0-2)*
3. Bind the interim bridge gate to an existing entity and attribute. *(P1-3)*
4. Fix the SoC anchor expression and note the misnamed capacity constant. *(P1-4)*
5. Define the day-rollover budget rule and add the midnight-spanning fixture. *(P1-5)*
6. Restate the replay band as decision robustness and derive it that way. *(P1-6)*

P2 items may be folded into the same revision; none individually blocks.

---

## Validation performed by this review

- Session Sync Checklist re-run for this transaction. Commit `4c9d8e8` was
  inspected before any write: it touches no `*PROTOCOL*` or `*CHECKLIST*` file
  and no path outside `docs/` and `config/docs/`, so no protocol changed and the
  documentation-only claim holds. Predecessor marker `indigo-ibis-keystone-6384`
  observed and reported; new marker `verdant-pangolin-sextant-2951` verified
  absent from the worktree and all commit history before the first write.
- §2 re-derived from first principles; §2.5's fixture recomputed independently.
- The §2.4 filter was checked against the §2.4 division denominator to confirm
  the v1 singularity is provably unreachable.
- Every entity, attribute, file and table cited in the revision was resolved
  against live state or the live filesystem, not against documentation.
- SoC resolution, anchor cadence and archive structure measured read-only from
  the Recorder database and `/config/solcast_solar/solcast.json`.
- No executable, package, helper, automation, actuator or live controller change
  was made. No shadow was implemented or deployed, per §17.
