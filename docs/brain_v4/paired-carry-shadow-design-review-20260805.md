# Independent design review — paired-carry shadows (cash-neutral and profit)

**Reviewing:** `docs/brain_v4/paired-carry-shadow-design-20260805.md` (commit `5cb43ff`)
**Review date:** 2026-08-06
**AI-WRITE-SYNC:** `ochre-goshawk-tandem-7412`
**Predecessor marker observed:** `teal-cassowary-ledger-4268` (from `/config/docs/session_logs/20260805_214751_aest__session_log__paired_carry_shadow_design_protocol_repair.md`, matching the `5cb43ff` commit trailer)

## Verdict

**FAIL** — for the design contract only. Do not begin implementation.

This is not a rejection of the idea. The economic premise in §1 is **correct and
empirically supported**, and this review found the first hard evidence in the
project that a profitable sell pathway exists (§ *Empirical screen* below). The
FAIL is because the contract as written contains a numerically undefined core
formula, an objective function that is degenerate and risk-seeking, and a safety
substitution that inherits a component this repository has already documented as
unsound. Those three are structural: you cannot implement against this contract
as it stands.

The fix set is bounded and specific. A revision resolving P0-1…P0-3 and
P1-4…P1-6 would very likely return `PASS_WITH_NOTES`.

Findings: **3 × P0, 7 × P1, 6 × P2.**

---

## Scope and evidence

Read in full: the design document; `config/scripts/brain4_ledger.py`;
`config/packages/brain4_ledger.yaml`; `config/packages/brain4_self_fund_shadow.yaml`;
`config/packages/brain4_economics.yaml` (cost-basis, break-even and
replacement-gate blocks); `config/scripts/brain4_ranked_engine.py` (hysteresis
and interval-parsing contract); `docs/brain_v4/bridge-coverage-redesign-plan-20260801.md`;
`docs/brain_v4/pending-improvements-review-20260731.md`.

**Live baseline (2026-08-06, verified, not from documentation):** controller
armed `on`; shadow mode `off`; `data_fresh True`; decision `Self Use`; bridge
`SURPLUS`; `overnight_required 9.73 kWh`; friction `0.03`; haircut `25`;
`buy_limit 0.20`; `min_profitable_spread 0.03`; `replacement_margin 0.05`;
`required_profitable_sell_price 0.1477`; `expected_replacement_price 0.2083`;
scorecard `attention`.

All helper names cited in the design's §11 exist live with the recommended
values. That part of the contract is sound.

---

## The stakes, stated plainly

The design's real economic content is not "pairing". It is the **removal of the
forward-replacement veto** for campaign energy, replaced by a bridge/reserve
feasibility test (§7:262–266).

Measured against live values, that is what the change is worth:

```text
live sell gate today   = replacement/rte + friction + margin
                       = 0.2083/0.88 + 0.03 + 0.05        = $0.3167/kWh
proposed campaign gate = buy_price/rte + friction + spread
                       = 0.05/0.88   + 0.03 + 0.03        = $0.1168/kWh
```

The proposal loosens the binding sell constraint by roughly **20 c/kWh**. The
justification is legitimate and is the strongest idea in the document — for
campaign energy the replacement cost is *observed*, not forecast, so pricing it
off a forecast refill is genuinely the wrong question. But it means every
remaining downside gate is now load-bearing to the tune of 20 c/kWh, which is
why P0-3 below is graded P0 rather than P1.

---

## P0 findings — must be resolved before implementation

### P0-1 — The core sizing formula is undefined and sign-inverting at prices that occur one snapshot in five

`§2:67`, `§2:81` and `§3:128–131` size the sale as:

```text
sell_kwh = buy_cost / (sell_price - friction)            # cash-neutral
sell_kwh = buy_cost / (sell_price - friction - spread)   # profit
```

With `friction = 0.03` and `spread = 0.03` the denominator is zero at
`sell_price = 0.03` (resp. `0.06`) and negative below it. The document never
defines what makes a sell interval *eligible* — `§5:210–211` bounds sale energy
by inventory, power, duration, permission and reserve, but imposes **no price
floor**, and `§5:212–214` only orders candidates highest-first, which does not
exclude bad ones once the accumulator has to keep going.

**Failure scenario:** buy 1 kWh at 5 c; the only later intervals are at 2 c
feed-in. `sell_kwh = 0.05 / (0.02 - 0.03) = -5.0 kWh`. Then
`retained_deliverable_kwh = 0.88 - (-5.0) = 5.88 kWh` — the shadow reports more
retained energy than was ever bought, `net_profit_aud` computes positive from a
negative quantity, and the `§3:132–133` accumulator ("stop at the minimum
partial interval that covers `buy_cost_aud`") never terminates, because each
additional interval *reduces* the accumulated contribution.

**This is not a corner case on this site.** Over the 937 archived price
snapshots (2026-07-18 → 2026-08-06):

| Condition | Snapshots | Share |
|---|---:|---:|
| `feed_in <= friction (0.03)` → cash-neutral denominator ≤ 0 | 186 | 19.9% |
| `feed_in < 0` (negative export price) | 36 | 3.8% |
| minimum observed feed-in | −$0.01 | |

One snapshot in five lands in the singular or sign-inverted region. Note the
incumbent `brain4_self_fund_shadow.yaml:84` already guards `slot.price > 0`;
this design has no equivalent and needs a stronger one.

**Required change:** define `eligible_sell_interval` explicitly as
`sell_price - friction - (spread if profit variant) > eps_price`, apply it as a
filter *before* any division, clamp `sell_kwh >= 0`, and add fixtures for
`sell_price < 0`, `sell_price == friction`, and
`friction < sell_price < friction + spread` (eligible for cash-neutral, not for
profit). The existing `foxess_export_curtailment` package exists precisely
because negative feed-in is routine here — cite it as the reason.

### P0-2 — Retained energy is the entire claimed benefit and is never priced; the resulting objective is degenerate and risk-seeking

`§5:219–223` ranks feasible plans:

```text
1. all safety/validity gates pass
2. required neutral/profit objective is achieved
3. retained deliverable energy is maximized
4. lower buy cost wins a tie
5. earlier completed campaign wins a further tie
```

For buy-block size `B` at a uniform buy price, `sell_kwh(B) = B·p_b/(p_s−f)` and

```text
retained(B) = B·rte − B·p_b/(p_s−f) = B·( rte − p_b/(p_s−f) )
```

Whenever the objective is feasible at all, the bracket is strictly positive, so
`retained(B)` is **strictly increasing in `B`**. Criterion 3 therefore always
selects the largest feasible buy — which directly contradicts `§5:216–217`:
"The planner should evaluate multiple feasible buy-block sizes rather than
always filling the battery." The evaluation happens; the ranking discards it.
Criterion 4 can then never bind at a uniform price, making it decorative — the
same defect class as `hold_min` in the ranked engine, which was read but never
enforced.

Worse than degenerate, it is **risk-seeking**. Criterion 3 is the only thing in
the document controlling position size, and it maximises it. `§6:243–246`
correctly identifies the downside ("if the sale never occurs…") and correctly
forbids counting mark-to-self-use value as realized profit (`§6:245–246`) — but
you cannot refuse to price a quantity and then rank plans by maximising it.
Without a numéraire for retained energy the two variants are also
**incomparable**: cash-neutral trades $0.03/kWh of realized profit for retained
kWh at an exchange rate the document never states.

**Required change:** introduce an explicit, conservative retained-energy value
`V_retained` ($/kWh, e.g. the forecast avoided-import price over the campaign
horizon, haircut applied), rank plans on
`net_profit_aud + V_retained · retained_deliverable_kwh − risk_penalty(B)`, and
publish `V_retained` as an attribute so the preference is auditable. Keep
`§6:245–246`'s discipline by reporting realized and modelled value in separate
fields — pricing it for *ranking* is not the same as *booking* it as profit. If
you decline to price it, then position size must be capped by an explicit
reviewed limit (e.g. max campaign kWh or max cash at risk), not left to an
unbounded maximiser.

### P0-3 — The only remaining downside gate is inherited from a component this repository has already declared unsound

`§7:262–266` removes the blanket replacement veto. What remains is `§7:254–257`:

```text
post_sale_stored_kwh      >= protected_floor_kwh
post_sale_bridge_gap_kwh  <= allowed_exit_threshold
```

and `§7:258–260` instructs: "The exact threshold and hysteresis must be
inherited from the existing bridge, not recreated as a new magic number."

Inheriting the existing bridge inherits a contract that
`docs/brain_v4/bridge-coverage-redesign-plan-20260801.md` — committed one commit
before this design, and still marked **"PROPOSED FOR INDEPENDENT REVIEW. NOT
IMPLEMENTED."** — describes as semantically wrong in three specific ways
(that plan, §1): an eligible interval in progress is treated as a horizon to the
*end* of the next forecast row; `24 h` with selector `capped — no eligible slot`
is treated as 24 hours of known load rather than as an absence of opportunity;
and surplus-through-dawn is allowed to dominate a day-runway calculation it
should not.

So the design deletes a 20 c/kWh gate and replaces it with a gate whose own
redesign plan is open and unimplemented. The instruction "inherit, don't
recreate" is right in principle and wrong in sequencing.

**Required change:** state an explicit ordering dependency — the carry design
must consume the **redesigned** `refill_opportunity` / `pre_refill_runway_gap`
contract (that plan, §2.1), not today's `hours_until_refill`. Until that lands,
v1 must additionally require `bridge_status == SURPLUS` with a stated positive
margin, and must fail closed on `unavailable_within_horizon` and `invalid_input`
rather than treating a capped 24 h as coverage. Add a fixture for exactly that
case: capped-no-eligible-slot must block both variants.

---

## P1 findings

### P1-4 — The §2/§3 apparatus reduces to the incumbent break-even bar; say so, because it changes what must be built

Cash-neutral is feasible iff some `S ≤ D = B·rte` satisfies `S(p_s−f) ≥ B·p_b`.
Maximising the left side at `S = D`:

```text
B·rte·(p_s − f) >= B·p_b   <=>   p_s >= p_b/rte + f
```

which is exactly `sensor.brain4_effective_sell_break_even`
(`config/packages/brain4_economics.yaml:406–414`) evaluated with
`cost_basis = campaign buy price`. The profit variant adds `spread` and lands
exactly on `sensor.brain4_required_profitable_sell_price`
(`brain4_economics.yaml:416–422`). The document's own fixture confirms it: at
`p_s = p_b/rte + f = 0.0868`, `sell_kwh = 0.05/0.0568 = 0.88 kWh` — precisely the
whole deliverable inventory, retaining nothing.

**Consequence:** the two "variants" are not two policies. They are one
eligibility test — the incumbent bar with an *observed* rather than *forecast*
cost basis — plus a **quantity** policy. That is a simplification worth taking:
eligibility needs no new engine, and the genuinely new and unsolved part is
quantity, which is P0-2. Rewrite §2/§3 to lead with the equivalence, and state
that `deliverable_kwh` exists only to bound quantity, not to establish
eligibility.

Note also a domain caveat: the incumbent `cost_basis` is `$/kWh of stored`
energy (`brain4_ledger.py:87–90` appends the SoC delta at the AC import price),
whereas the design's `p_b` is `$/kWh of AC import`. They coincide numerically
only because the incumbent books no charge-side loss. Document which convention
the new engine uses and why it may be compared with the other.

### P1-5 — §4.4 mixes accounting domains, violating §3's own opening rule

`§3:95–96` opens: "Do not mix AC meter energy, battery-stored energy, and useful
export-equivalent energy in one variable." `§4:176–179` then caps campaign
inventory — which the §3 table defines in the **AC-export-equivalent** domain
(`deliverable_kwh`, `§3:103`) — by "total battery energy available above the
protected reserve", a **stored/DC** quantity, with no conversion.

`§7:254` gets this right (`post_sale_stored_kwh >= protected_floor_kwh`), which
makes §4.4 an inconsistency rather than a convention.

**Required change:** restate §4.4 in the stored domain —
`campaign_stored_kwh <= max(0, battery_stored_kwh − protected_floor_kwh)` — and
add a unit assertion to fixture 15 (`§10:352`) that fails if a stored-domain and
an AC-domain variable are ever compared directly.

### P1-6 — Friction is charged only on export, but the campaign creates the charge cycle; "cash-neutral" is optimistic and the label overstates

`§3:105` defines `friction_cost_aud = sell_export_kwh * friction`. That matches
the incumbent, where friction is one cycle's wear per exported kWh — correct
*there*, because the energy was already in the battery and its charge was sunk
(see the rationale comment at `brain4_economics.yaml:855–860`).

A carry campaign is different: it **causes** a charge of `buy_grid_kwh` that
would not otherwise occur, and only `sell_export_kwh` of it is charged friction.
The retained portion — the entire claimed benefit — carries un-costed charge-side
wear. On the document's own fixture (`§2:64–73`): `B = 1.0`, `S = 0.4167`, so the
uncosted wear is `0.03 × (1.0 − 0.4167) ≈ $0.0175` against a `$0.05` buy —
**35% of the acquisition cost**, omitted.

Separately, the label is wrong in a way this project has been burned by before.
"Cash-neutral" means only that the sale's cash repays the buy's cash. It does not
mean value-neutral: it omits charge-side wear and the opportunity value of the
sold energy. `brain4_self_fund_shadow.yaml:6–19` is a header rewritten after
exactly this failure ("the original header below overstated what this computes"),
and `pending-improvements-review-20260731.md` §"P1 — self-fund SELL shadow
overstates the economic claim" is the finding that forced it.

**Required change:** decide and document whether `friction` is per-exported-kWh
or per-cycle; if the campaign creates the charge, apply it to `buy_grid_kwh` as
well, or justify not doing so in the document body. Rename the variant to
`sale_funds_purchase` (or `cash_recovery`) so no reader takes `cash_neutral` as
"risk-free", and put the omission in the sensor attributes, not only in the
design doc — the self-fund precedent is that limitations must travel with the
number.

### P1-7 — No measurement source is named for `buy_grid_kwh` or `campaign_stored_kwh`, and on this system that choice is load-bearing

`§4:173–175` requires "actual interval price and grid-attributed energy, not a
forecast price and not raw SoC gain priced wholly as grid" — correct in
principle, but no entity, sensor or table is named anywhere in the document.

On this inverter that is not a detail. `fox_invbatpower` over-reports discharge
by a constant ~276 W and `sensor.fox_home_load_power` inherits it (it is a
template built from `pv + grid + fox_invbatpower`); `sensor.fox_load_power` is
the clean native register. A campaign attribution built on the wrong one accrues
a ~0.28 kW × duration error directly into `buy_grid_kwh`, i.e. straight into
`buy_cost_aud`. The design also does not reuse the incumbent `grid_share`
attribution that already splits a SoC gain between grid and solar
(`brain4_ledger.py:191–194`), and will otherwise re-solve that problem
differently.

**Required change:** name the exact source for each of `buy_grid_kwh`,
`campaign_stored_kwh` and the SoC series; state each one's known bias and
direction; reuse `grid_share` rather than reimplementing attribution; and add a
fixture where solar charges the battery during a buy interval and only the
grid-attributed fraction may enter `buy_cost_aud`.

### P1-8 — No anti-churn contract; §5.8 conflicts with the ranked engine's hard-won hysteresis

`§5:212–214` requires taking "only the partial final interval required", and the
plan is re-solved every tick. The document specifies no minimum sale dwell, no
re-entry refractory and no minute budget.

The ranked engine already encodes the answer, and it took three failed replay
iterations to find it: `brain4_ranked_engine.py:70–73` —
`HYSTERESIS_MIN = 30`, `EXIT_PRICE_MARGIN = 0.02`, `MIN_HOLD_MIN = 20`,
`REENTRY_REFRACTORY_MIN = 20`, plus a day-anchored minute budget
(`:248–249`). The lesson recorded there is that forecast repricing moves the
threshold by hours-of-slots at once, so **time** hysteresis is required;
no value deadband can damp it. A partial-final-interval optimiser re-solved
against a repriced forecast is precisely that failure mode.

`§10:363` does require the replay to report "added mode starts and total Force
Charge/Discharge minutes" — good, but that is measurement, not a constraint.

**Required change:** state explicitly that the campaign sell schedule inherits
`MIN_HOLD_MIN`, `REENTRY_REFRACTORY_MIN` and the day-anchored minute budget, or
state why a campaign-scoped schedule is exempt. Add a fixture in which forecast
repricing between ticks would otherwise move the selected final interval, and
assert the schedule does not change within the hold window.

### P1-9 — The replay's branch model is unspecified, so the economic claim is not yet defensible

`§10:369–371` is right and important: the replay "must not claim causal profit
after a counterfactual action changes SoC. It should stop or branch the physical
trajectory explicitly rather than reuse later recorded SoC as if the proposed
trade had occurred." This is the correct instinct, and it is the specific error
this project made on 2026-07-19 (a model validated against the same biased
sensor it was built from).

But the document does not say what replaces the recorded trajectory. Once you
branch, SoC must be propagated by a simulated house load and solar — and the
load model is itself the subject of an active cutover whose error is known to
**change sign** across the evening (understating early, overstating after 21:00).
A 30-day branch accumulates that error silently.

**Required change:** specify the branch propagation model; bound causal claims to
campaigns completing within a stated horizon (≤ 24 h is defensible; multi-day is
not); and report a sensitivity band derived from the measured load-model error
rather than a single point estimate. A campaign whose branch exceeds the horizon
should be reported as *observed-eligible* only, with no profit attributed.

### P1-10 — The soak and replay gates are day-counted, but opportunities are episodic and clustered

`§10:376–377` requires "at least 14 complete days, including a natural
qualifying buy and a later sell opportunity", and `§11` row 9 restates it.
Measured over the archive (see below), qualifying pairs occurred on **8 of 20
days, in two tight clusters**, with 12 days at zero. A 14-day window could
contain an entire cluster or none of one, so the gate does not measure what it
intends to measure. The same applies to the 30-day replay: a window ending
2026-08-06 contains two clusters; one ending 2026-07-24 contains zero. A single
aggregate over an arbitrary window is a window-selection artifact.

**Required change:** make the soak gate **event-counted**, not day-counted —
e.g. ≥ 5 confirmed campaigns spanning ≥ 2 distinct opportunity clusters, plus
≥ 3 days on which the shadow correctly produced `no_later_sell_candidate`. Make
the replay report per-day and per-cluster results alongside the aggregate, and
state the window's cluster count in any headline number.

---

## P2 findings

- **P2-11 — The `sqrt(rte)` split is cosmetic for cash, but not for safety.**
  Every cash output in §3 depends only on the product `eta_charge · eta_discharge
  = rte`, so the split at `§3:112–119` changes nothing there. It *does* change
  `stored_kwh_consumed_by_sale = sell_export_kwh / sqrt(rte) = 1.066 × S`,
  versus `1.136 × S` under the incumbent all-loss-at-discharge convention — i.e.
  the split makes the §7 reserve projection about **6% less conservative**.
  Either validate the projection against measured SoC drawdown per exported kWh
  (SoC is the physical truth on this system) or carry the more conservative
  convention in the safety check only, and say which.

- **P2-12 — The state table is presented as exhaustive but is not.** `§8:288–299`
  has no `expired` state (expiry is described at `§4:180–182` and surfaced only
  as an attribute), and no state for a negative or zero buy price, where the
  objective is met with `sell_kwh = 0`. Add `expired` and
  `objective_already_met`.

- **P2-13 — Rounding tolerance is never quantified** though `§3:142–143` and
  `§10:352` both depend on it. State it (e.g. ±$0.005 cash, ±0.001 kWh).

- **P2-14 — Charge-power taper is not modelled.** `§5:207–209` bounds buy energy
  by "configured charge power" × duration; FoxESS charge rate tapers hard near
  full SoC, so a plan sized at flat 9 kW over-buys on the final block. Add a
  derate or a taper model, and a fixture at high starting SoC.

- **P2-15 — Reconciliation with the tranche ledger is unspecified.** The ledger
  consumes cheapest-first on a sell (`brain4_ledger.py:100,196`). If campaign
  energy is not the cheapest tranche, the two accounting systems disagree about
  which energy left the battery. Usually campaign energy *is* cheapest, which is
  why this is P2 — but state the rule and add fixture 16: campaign energy is not
  the cheapest tranche.

- **P2-16 — Answer §6's open question here.** `§6:236–238` asks the review to
  decide whether conservative solar headroom comes from the calibrated solar
  sufficiency model or a dedicated pre-sale integral. **Use the dedicated
  integral.** The solar sufficiency shadow is not calibrated or approved — it is
  carried in the scorecard as presentation-only pending calibrated coverage
  scoring — so v1 must not take a safety input from it. Build a small, explicitly
  conservative pre-sale solar integral over the forecast to the planned sale,
  with the existing `brain4_solar_haircut_pct` (live: 25) applied, and fail
  closed when it is unhealthy, per `§6:239–241`.

---

## What the design gets right

Recorded so a revision does not lose it:

- `§5:191–196` refuses to consume the incumbent ranked-window timestamps and
  refuses to assume 30-minute rows. That matches the real Amber contract (mixed
  5/30-minute durations, `nem_date` is the interval *end*, starts land at
  `:00:01`, and the `forecasts` array excludes the current interval — which
  `§5:198–199` handles by merging the current interval explicitly).
- `§5:200–202` rejects overlapping-conflict and stale rows explicitly. That
  directly answers two open P1s from `pending-improvements-review-20260731.md`
  ("partial overlaps are silently assigned an arbitrary price" and "does not yet
  fail closed on stale inputs").
- `§4:153–166`'s prospective/confirmed split, and the invariant that no
  `would_sell_*` may become true on forecast evidence alone, is the correct
  shape and is the right guard against phantom energy.
- `§9:316–330`'s isolation contract is strong and specific (no token, SELECT-only
  Recorder, own state files, no reference from the apply path).
- `§1:36–39`'s characterisation of `sensor.brain4_self_fund_shadow` is
  **accurate** — verified against that package's own header
  (`brain4_self_fund_shadow.yaml:10–25`).
- `§10:369–371`'s causality rule is the right instinct (see P1-9 for what it
  still needs).

---

## Empirical screen — the value case, measured

The design should not be built before someone checks that the opportunity
exists; two prior engines in this project were built, proven correct, and found
to have no value case. That screen is cheap, so this review ran it rather than
recommending it.

**Method.** Realized prices reconstructed from `amber_forecast_archive`
(`actual_now` at each snapshot), 937 snapshots, 2026-07-18 → 2026-08-06. For
every snapshot with `buy_now <= 0.20` (the live `brain4_buy_limit`), take the
best realized feed-in price in the following 24 h and test it against the
profit-carry bar `buy_now/0.88 + 0.03 + 0.03`.

| Metric | Result |
|---|---:|
| Snapshots with `buy_now <= 0.20` | 647 |
| …with a later sell clearing the **profit** bar | **100** |
| …with a later sell clearing the **cash-neutral** bar | 155 |
| Best margin over the profit bar | **$0.1959/kWh** |
| Days with ≥ 1 qualifying pair | **8 of 20** |

Per-day, qualifying pairs cluster sharply: zero on 18–24 Jul, then 14/12/9/5/17/12/2
on 25–31 Jul, zero on 1–3 Aug, then 15/14 on 4–5 Aug. On opportunity days
feed-in reached 26–29 c while cheap buys sat at 2–5 c.

**Interpretation.** This is the first evidence in the project that a profitable
sell pathway exists, and it explains why: the earlier findings that "no
profitable sell existed" were all evaluated against the ~31.7 c replacement bar.
Against an ~11.7 c observed-cost bar the picture is different. **The premise in
§1 is sound.**

**Caveats — this is an upper bound, not an expected return.** It uses perfect
foresight (the best *realized* later price), 30-minute sampling, and applies no
SoC, bridge, solar-headroom or charge/discharge-power feasibility. It does not
net the charge-side wear identified in P1-6. Real operation runs on forecasts
whose measured MAE is 2.0 c at 1 h and 4.8 c at 24 h, so a material fraction of
these 100 will not survive. Treat it as justifying the build, not as sizing the
prize — and note that its clustering is the direct evidence for P1-10.

---

## Answers to §11's decision table

| # | Question | Review answer |
|---:|---|---|
| 1 | Profit target | **Agree.** `brain4_min_profitable_spread` exists live at 0.03; reuse it per exported kWh. |
| 2 | Efficiency split | **Agree for cash, amend for safety.** The split is cosmetic for every cash output; carry the conservative convention in the §7 reserve projection (P2-11). |
| 3 | Buy ceiling | **Agree.** `brain4_buy_limit` exists live at 0.20; cheapest-first ranking; expose the max selected buy price. |
| 4 | Solar reservation | **Amend.** Dedicated conservative pre-sale integral with the 25% haircut — *not* the uncalibrated sufficiency model (P2-16). |
| 5 | Campaign concurrency | **Agree.** One open campaign for v1. |
| 6 | Inventory attribution | **Agree in principle, incomplete.** Name the sensors and their biases, and reuse `grid_share` (P1-7). |
| 7 | Replacement handling | **Agree with the principle, reject the sequencing.** The observed-cost basis is correct; the substituted gate must consume the redesigned bridge contract first (P0-3). |
| 8 | Profit optimization | **Reject as written.** "Minimum sale energy" is unpriced and the maximiser is risk-seeking (P0-2). |
| 9 | Live shadow soak | **Amend.** Event-counted, not 14 days (P1-10). |
| 10 | Promotion | **Agree.** Out of scope. |

---

## What would make this PASS

1. Define sell-interval eligibility with a price floor above `friction + spread`;
   clamp and fixture the negative/zero-denominator cases. *(P0-1)*
2. Either price retained energy explicitly and rank on total value, or cap
   position size with a reviewed limit. *(P0-2)*
3. Make the redesigned bridge contract an explicit ordering dependency, and fail
   closed on capped/invalid refill opportunity in the interim. *(P0-3)*
4. Lead §2/§3 with the break-even equivalence and scope the new engine to
   quantity, not eligibility. *(P1-4)*
5. Restate §4.4 in the stored domain; add the unit assertion. *(P1-5)*
6. Resolve the friction convention and rename the cash-neutral variant. *(P1-6)*
7. Name every measurement source and its bias; reuse `grid_share`. *(P1-7)*
8. Inherit the ranked engine's hold/refractory/budget, or justify exemption. *(P1-8)*
9. Specify the replay branch model and bound the causal claim. *(P1-9)*
10. Convert the soak and replay gates to event/cluster counts. *(P1-10)*

P2 items may be folded into the same revision or tracked; they do not
individually block.

---

## Validation performed by this review

- Session Sync Checklist A–E: **pass.** Repo identity confirmed
  (`willisss/home-assistant-workspace`, `main`, `HEAD 5cb43ff`); all eight
  canonical docs present; README links present; predecessor marker observed and
  new marker declared before the first write; remote session-log directory
  present with newest five listed; live baseline spot-check as recorded above.
- Every helper and sensor name cited from the design's §11 was resolved against
  live state, not against documentation.
- The break-even equivalence in P1-4 was verified algebraically and confirmed
  against the design's own §2 fixture.
- The price-distribution and pairing figures were computed from
  `amber_forecast_archive` on the live Recorder database (read-only `SELECT`).
- No executable, package, helper, automation, actuator or live controller change
  was made. No shadow was implemented or deployed, per the design's §13.
