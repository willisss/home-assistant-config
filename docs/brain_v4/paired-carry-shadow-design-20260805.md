# Brain4 paired-carry shadows — sale-funded purchase and profit design v5

**Status:** FIFTH-REVISION DESIGN ONLY — v4 re-review returned
`PASS_WITH_NOTES` (0 P0 / 1 P1 / 3 P2); its bounded evidence-plan notes are
addressed on paper here; pending independent v5 closeout re-review; not
implemented.
**Original design:** 2026-08-05 (`5cb43ff`)
**Adversarial reviews:**
- `paired-carry-shadow-design-review-20260805.md` (`ada701e`) — v1 `FAIL`,
  3 P0 / 7 P1 / 6 P2; all verified closed by the next review.
- `paired-carry-shadow-design-rereview-20260806.md` (`a6dbfa1`) — v2 `FAIL`,
  2 new P0 / 4 new P1 / 5 new P2; architecture accepted.
- `paired-carry-shadow-design-v3-rereview-20260806.md` (`08adc2d`) — v3 `FAIL`,
  1 new P0 / 3 new P1 / 3 new P2; all v2 findings verified closed.
- `paired-carry-shadow-design-v4-rereview-20260806.md` (`f3e9c82`) — v4
  `PASS_WITH_NOTES`, 0 P0 / 1 P1 / 3 P2; all v3 findings verified closed and
  the architecture accepted.
**Revision date:** 2026-08-06
**AI-WRITE-SYNC:** `cobalt-quokka-almanac-4726`

## Decision requested

Re-review one isolated accounting engine with two parameterised policy views:

1. **Sale-funded purchase** (`spread = 0`) — after a confirmed cheap buy, sell
   the smallest amount of campaign energy whose revenue covers the complete
   acquisition cost and the modelled full-cycle friction of all energy acquired.
2. **Profit carry** (`spread = brain4_min_profitable_spread`) — use the same
   confirmed campaign and sell the smallest amount whose revenue additionally
   earns the required spread on every exported kWh.

The former was called “cash-neutral” in v1. That name is retired because it
could be read as value-neutral or risk-free. Both views use one engine and one
snapshot. Their only economic parameter difference is `spread`.

This revision does not authorize a package, helper, service call, automation,
dashboard action, or actuator change. All existing reviews are immutable records
of what failed; this document is the proposed repaired contract.

## 1. Economic scope and empirical reason to continue

The live sell path prices every exported kWh as though it must be replaced at a
future forecast refill price:

```text
sell now >= expected replacement / RTE + friction + replacement margin
```

That remains a useful duress guard for ordinary battery energy. It is the wrong
cost basis for energy acquired by a completed, measured cheap-buy campaign. For
that energy, acquisition price and quantity are observed facts.

The independent reviews screened 937 archived price snapshots from 2026-07-18
through 2026-08-06. Of 647 snapshots at or below the live 20 c/kWh buy limit,
100 had a later realized feed-in price above the observed-cost profit bar. After
the v4 battery-bound solar gate was applied, 49 of those 100 price pairs survived
across 8 of 20 days in two clusters. Those are upper-bound, perfect-foresight
screens, not forecasts or achievable-profit estimates, but the joint result
establishes a value case for an isolated shadow and is the relevant headline for
this complete contract.

The existing `sensor.brain4_self_fund_shadow` remains a gross-revenue diagnostic.
It does not subtract acquisition cost, RTE loss, friction, or replacement policy
and is not an economic oracle.

## 2. Eligibility is the incumbent break-even algebra with observed cost

### 2.1 Variables and tolerances

For one confirmed campaign:

```text
B = buy_grid_kwh                         # AC import kWh attributed to charging
C = buy_cost_aud                         # sum(B_i * actual import price_i)
r = round-trip efficiency                # brain4_round_trip_efficiency
D = B * r                                # conservative AC-export equivalent
f = battery friction AUD/kWh             # brain4_battery_friction_aud_per_kwh
m = variant spread AUD/kWh exported      # 0 or brain4_min_profitable_spread
F = D * f                                # full-cycle friction for ALL acquired deliverable energy
S = total selected sale export kWh
R = sum(S_i * actual/forecast export price_i)
```

Numerical constants for the first isolated shadow:

```text
EPS_PRICE = $0.0001/kWh
CASH_TOL  = $0.005
ENERGY_TOL = 0.001 kWh
```

All raw calculations use unrounded decimals. Rounding is presentation-only.
Assertions use the tolerances above. The measurement-derived position and
anchor constants are defined in §§3.3–4 because they depend on battery capacity
and the observed buy duration; they are not flat numerical tolerances.

### 2.2 Friction convention

The v1 design charged friction only to exported energy, leaving the retained
portion uncosted. V2 treats the existing friction helper as a conservative
full-cycle allowance per deliverable kWh. Every acquired deliverable kWh will
eventually discharge either to export or self-use, so the campaign books
`F = D * f` once for the whole acquired lot.

This is neither an export-only omission nor a double charge. The modelled
friction is fixed once the buy is confirmed and does not change when the same
campaign chooses a different sale quantity. Attributes must publish
`friction_convention: full_campaign_deliverable_once` and both `D` and `F`.

`F` is deliberately booked on deliverable energy `D`, not charge throughput
`B`. That preserves exact equivalence with the incumbent sell-price friction
helper and prices the campaign's deliverable inventory consistently. It is not
a physical battery-wear estimate and is about 12% lower than `B * f` at
`r = 0.88`; publish `charge_throughput_friction_sensitivity_aud = B * f`
separately so that limitation cannot be hidden or mistaken for booked profit.

Realized cash and modelled economics remain separate:

```text
realized_cash_aud = export_revenue_aud - buy_cost_aud
modelled_profit_aud = realized_cash_aud - campaign_friction_cost_aud
retained_value_aud = null                # deliberately not priced or booked in v1
```

### 2.3 Exact equivalence and the genuinely new part

If the complete deliverable inventory were sold at one price `p_s`, the variant
is feasible exactly when:

```text
D * (p_s - m) >= C + F

p_s >= C / D + f + m

for one uniform buy price p_b:
p_s >= p_b / r + f + m
```

That is the incumbent effective break-even/profitable-sell algebra evaluated
with the campaign’s observed weighted buy price rather than the blended battery
basis or forecast replacement price. No new price-eligibility theory is needed.
The new work is confirmed campaign attribution and bounded sale quantity.

The incumbent ledger stores a `$/kWh of stored-energy` basis while `B` here is
AC import. They must not be numerically substituted for one another. Campaign
eligibility uses `C / D`; the ledger is used only for the reconciliation gate in
§5.4.

### 2.4 Sell-interval filter — before division or accumulation

For each variant, an interval is eligible only when all of these are true:

```text
isfinite(sell_price)
sell_price - f - m > EPS_PRICE
interval starts after the confirmed buy leg
interval is within the campaign's <=24 h horizon
all market, campaign, solar, ledger and reserve inputs are healthy
```

The `sell_price - f - m` filter is deliberately applied before division and is
a defensive price floor, not a second friction charge. It also aligns with the
negative-export-price protection already required by the FoxESS export
curtailment package. Negative, zero, singular and sign-inverting prices can
never enter the accumulator.

For a multi-interval objective this row filter is intentionally stricter than
mathematically necessary: a low row with `0 < sell_price - m <= f` could make a
positive aggregate contribution, but the design rejects it unless that row can
individually clear the full-cycle per-kWh floor. This safe false-negative policy
keeps every selected interval independently intelligible and must not be relaxed
as a tuning change.

For one uniform eligible sell price:

```text
raw_required_sell_kwh = (C + F) / (sell_price - m)
```

If `C + F <= CASH_TOL`, select zero and state `objective_already_met`. Otherwise
the denominator must already have passed the positive §2.4 filter. If
`raw_required_sell_kwh > D + ENERGY_TOL`, state `uneconomic`; do not hide the
failure by clamping it to `D`. Only a feasible result is finally bounded against
floating-point noise as `max(0, min(raw_required_sell_kwh, D))`.

For multiple intervals, sort eligible intervals by export price descending,
then by start time ascending. Each selected interval contributes:

```text
objective_contribution_aud = sell_kwh_i * (sell_price_i - m)
```

Stop at the minimum partial final interval whose accumulated contribution is at
least `C + F - CASH_TOL`. Never keep accumulating through an ineligible row.

After allocation, recompute from unadjusted cash:

```text
modelled_profit_aud = R - C - F

sale-funded-purchase requires modelled_profit_aud >= -CASH_TOL
profit-carry requires
    modelled_profit_aud >= m * S - CASH_TOL
```

The same raw-before-bound rule applies to the multi-interval accumulator: if all
eligible deliverable energy cannot reach `C + F - CASH_TOL`, the result is
`uneconomic`, never a full-inventory success fabricated by a clamp.

### 2.5 Canonical fixture, revised

For the fixed 4 AC kWh measurement lot in §4 bought at 5 c, `r = 0.88`,
`f = 3 c`, and a later 15 c sell:

```text
B = 4.0000 kWh
C = $0.2000
D = 3.5200 kWh
F = 3.5200 * $0.03 = $0.1056
```

Sale-funded purchase:

```text
S = (0.2000 + 0.1056) / 0.15 = 2.0373 kWh
retained = 3.5200 - 2.0373 = 1.4827 kWh
modelled_profit = $0.0000
```

Profit carry at a 3 c/kWh exported spread:

```text
S = (0.2000 + 0.1056) / (0.15 - 0.03) = 2.5467 kWh
retained = 3.5200 - 2.5467 = 0.9733 kWh
modelled_profit = 2.5467 * 0.03 = $0.0764
```

The owner’s simple 5 c for 60 minutes / 15 c for 20 minutes identity remains
the correct frictionless intuition. The longer sell quantities above are the
explicit cost of RTE and full-campaign friction rather than an unexplained
replacement premium.

## 3. Accounting domains and exact measurement sources

### 3.1 Domain table

| Quantity | Domain | Definition |
|---|---|---|
| `buy_grid_kwh` | AC import | Integrated grid-attributed charging power in confirmed buy intervals |
| `buy_cost_aud` | cash | Sum of confirmed AC import kWh × actual interval import price |
| `campaign_stored_kwh` | battery/stored | Positive measured SoC-energy gain attributed to grid share |
| `campaign_ledger_basis_aud_per_kwh` | ledger stored-cost convention | Stored-gain-weighted actual import price: `sum(grid_attributed_stored_gain_i * price_i) / campaign_stored_kwh`; deliberately mirrors the incumbent ledger’s no-charge-loss booking |
| `deliverable_kwh` | AC export equivalent | `buy_grid_kwh * rte`; price-accounting inventory only |
| `sell_export_kwh` | AC export | Campaign quantity assigned to confirmed/forecast sell intervals |
| `stored_kwh_consumed_by_sale` | battery/stored | `sell_export_kwh / rte` for reserve safety |
| `campaign_friction_cost_aud` | cash-equivalent | `deliverable_kwh * friction` |
| `retained_deliverable_kwh` | AC export equivalent | `max(0, deliverable_kwh - sell_export_kwh)` |

No stored-domain value may be compared directly with an AC import/export value.
Pure-engine assertions carry a domain tag and reject cross-domain comparisons.

### 3.2 Source contract and known bias

| Measurement | Exact source | Use and known limitation |
|---|---|---|
| Grid import power | raw `sensor.fox_grid_consumption` | Native FoxESS import register. Includes whole-site load, so using it in `grid_share` can over-attribute charging when house load is high; that overstates campaign cost and is conservative. No zero-coercing fallback is allowed. |
| Battery charge power | raw `sensor.fox_battery_charge` | Positive charging power used by the incumbent ledger attribution. Missing/non-numeric/old data blocks confirmation. |
| Fast stored-energy series | `sensor.brain4_fast_soc_kwh` | Near-real-time integrator using `sensor.fox_invbatpower`; inherits that register’s known ~276 W discharge-side bias and periodic re-anchors. It is not an independent meter. |
| Hard SoC anchor | `raw sensor.fox_battery_soc / 100 * battery_capacity_kwh`, where `battery_capacity_kwh` comes from raw `sensor.fox_bms_kwh_remaining` | `fox_bms_kwh_remaining` is misleadingly named: live it is the 40.32 kWh capacity constant, not remaining energy. The SoC value is integer percent, so the anchor quantum is `capacity * 0.01 = 0.4032 kWh`. Required before/after a buy; not sufficient alone for interval attribution. |
| Actual import price | `sensor.amber_general_price` with its exact current interval boundaries | Acquisition cash. Forecast price may plan but never confirm cost. |
| Actual export price | `sensor.amber_feed_in_price` with its exact current interval boundaries | Realized sale cash. Forecast price may plan but never confirm revenue. |
| Prospective house-load profile | `profile_kw_median` emitted by `/config/scripts/brain4_load_profile.py --hours <buy-end-to-sale-hours> --start-offset-h <now-to-buy-end-hours> --days 7 [--as-of <snapshot>]`, using raw `sensor.fox_load_power` and its existing TeslaMate lower-bound subtraction | Exact Step-3 median hour-of-day model. The carry adapter invokes the existing read-only builder for the same snapshot/as-of time and requires `ev_subtracted == true`, `ratio_ok == true`, all 24 hours, `samples_min >= 5`, and no `error`; it never substitutes the raw fallback. Used only to net prospective PV in §7.1. |
| House load for replay | raw `sensor.fox_load_power` | Native load register. Do not use `sensor.fox_home_load_power`, which inherits the ~276 W inverter-power bias. |
| PV for replay | `sensor.pv_power_fox` | Recorded exogenous PV series for the counterfactual branch. |
| Prospective solar curve | `/config/solcast_solar/solcast.json` | Local Solcast integration file, read-only; `last_updated` supplies freshness and `siteinfo.*.forecasts` supplies literal numeric keys `pv_estimate10`, `pv_estimate`, and `pv_estimate90` in 30-minute rows. No HA token or stringified template attribute is required. |

The engine reuses the incumbent ledger attribution exactly:

```text
grid_share_t = clamp(
    fox_grid_consumption_kw_t / fox_battery_charge_kw_t,
    0,
    1
) when fox_battery_charge_kw_t > 0

buy_grid_kwh += grid_share_t * fox_battery_charge_kw_t * dt_hours
campaign_stored_kwh += grid_share_t * max(0, delta_fast_soc_kwh_t)
total_integrated_stored_gain_kwh += max(0, delta_fast_soc_kwh_t)
```

This is attribution, not electron identity. If the raw grid or charge source is
unavailable, the `grid_import_power_kw` template’s `float(0)` fallback must not
be used; confirmation stays pending/invalid.

### 3.3 Confirmation checks

A prospective buy becomes confirmed only when:

1. actual interval import prices and exact boundaries are complete;
2. measured grid-attributed AC import reaches at least
   `FIXED_CAMPAIGN_BUY_GRID_KWH_V1 - BUY_ATTRIBUTION_SHORTFALL_TOL_KWH_V1`;
   attribution then follows §4's explicit under/over-delivery rule;
3. `max(0, buy_cost_aud) <= MAX_CAMPAIGN_CASH_AUD_V1 + CASH_TOL`;
4. no fast-SoC anchor jump, implausible delta, or source gap crosses the buy;
5. the first valid raw SoC anchor after the buy is compared with the last valid
   pre-buy anchor, and that **total** measured stored-energy gain is at least
   `MIN_CONFIRMABLE_STORED_GAIN_KWH` from §4;
6. that hard-anchor gain is directionally consistent with
   `total_integrated_stored_gain_kwh` within the derived tolerance below; and
7. campaign stored energy is bounded by the current safe stored-energy surplus.

The tolerance is derived per campaign rather than configured flat:

```text
soc_quantum_kwh = battery_capacity_kwh * 0.01
anchor_reconcile_tol_kwh =
    soc_quantum_kwh
    + abs(FAST_SOC_BIAS_KW_V1) * buy_elapsed_hours

FAST_SOC_BIAS_KW_V1 = 0.276 kW       # versioned measured bias allowance
anchor_reconcile_tol_kwh < MIN_CONFIRMABLE_STORED_GAIN_KWH
```

The one-quantum term covers the maximum combined rounding error of two integer
SoC anchors; the duration term exposes the fast integrator's known bias rather
than pretending it is an independent meter. If the strict final inequality does
not hold, the campaign is `measurement_lot_blocked` and cannot confirm.

The post-buy anchor deadline is also evidence-derived. Before planning, query
Recorder read-only for positive gaps between consecutive
`sensor.fox_battery_soc` state changes over the trailing 30 retained days. With
at least 100 gaps spanning at least 7 days, calculate the nearest-rank P90 and
freeze for the campaign:

```text
anchor_timeout_min = ceil_to_5_minutes(p90_anchor_gap_min + 15 minutes)
ANCHOR_TIMEOUT_MAX_MIN_V1 = 240 minutes
```

Insufficient samples or a derived timeout above 240 minutes yields
`anchor_cadence_unknown` before a buy. Until the frozen deadline the state is
`buy_pending_confirmation`; if no valid post-buy anchor arrives, terminate as
`anchor_timeout` with the P90, margin, sample count and elapsed minutes retained.
No `would_sell` may assert while confirmation is pending or timed out.

The anchor check and campaign attribution are deliberately separate. The hard
anchor validates the fast integrator on **total** stored gain, including any
co-incident solar. It is never compared with `campaign_stored_kwh` and never
proves grid attribution. Grid attribution is proven independently by the raw
grid/charge `grid_share` integral and its fixed-lot threshold; only that
grid-attributed stored fraction enters campaign inventory, cost basis and sale
rights. Thus solar co-charging neither creates campaign energy nor causes a valid
grid buy to fail merely because total and grid-attributed gains differ.

The all-day anchor-gap population deliberately overstates active-buy latency:
idle periods dominate gaps between integer SoC state changes, while a 4 kWh
charge crosses roughly ten 0.4032 kWh quanta and normally produces updates every
few minutes. Retaining the trailing-all-day P90 is a conservative timeout policy,
not an estimate of active-charge polling cadence; fixtures must label both the
population and that reason.

## 4. Position size is fixed by measurement and bounded by cash

The design does not price retained energy and does not maximize it. Position
size is fixed large enough for the confirmation invariant to discriminate, while
risk is capped in dollars:

```text
FIXED_CAMPAIGN_BUY_GRID_KWH_V1 = 4.000 kWh
BUY_ATTRIBUTION_SHORTFALL_TOL_KWH_V1 = 0.050 kWh
MIN_CONFIRMATION_QUANTA_V1 = 8
MIN_CONFIRMABLE_STORED_GAIN_KWH =
    MIN_CONFIRMATION_QUANTA_V1 * battery_capacity_kwh * 0.01
    # 3.2256 kWh at the live 40.32 kWh capacity
MAX_CAMPAIGN_CASH_AUD_V1 = $1.00
SELL_BUDGET_START_MARGIN_MIN_V1 = 5 minutes

feasible_buy_cap_kwh = min(
    exact_interval_charge_cap_kwh,
    site_grid_cap_kwh,
    physical_headroom_cap_kwh,
    solar_adjusted_headroom_cap_kwh,
    taper_cap_kwh
)

selected_buy_grid_kwh = 4.000 only when all of:
    feasible_buy_cap_kwh >= 4.000
    max(0, forecast_acquisition_cost_aud) <= $1.00
    derived anchor_reconcile_tol_kwh < MIN_CONFIRMABLE_STORED_GAIN_KWH
    campaign_budget_remaining_min >= estimated_sale_minutes_max_variant + 5
otherwise no campaign starts; the lot is never shrunk to fit
```

`site_grid_cap_kwh` uses the existing apply-path headroom formula, evaluated
over the exact interval: `brain4_max_grid_draw_kw - (brain4_grid_draw_kw +
fox_battery_discharge - fox_battery_charge) - brain4_grid_cap_margin_kw`, then
bounded at zero. Invalid cap inputs block the plan; they do not fall back to the
configured charge rate.

The cash bound applies to positive acquisition exposure; a negative import price
does not create negative risk or permit a larger lot. At the owner's 5 c/kWh
example, the 4 kWh campaign risks $0.20; at the current 20 c/kWh buy ceiling it
risks $0.80. The independent $1.00 cap still blocks silent exposure expansion if
the buy-price helper is later raised.

The engine may publish `uncapped_feasible_buy_kwh`, but it must not select or
recommend any different quantity. A physical cap below 4 kWh produces
`measurement_lot_blocked`; forecast cash above $1.00 produces
`cash_exposure_blocked`. At the live 20 c/kWh buy ceiling the latter is dormant
by construction (`4 * $0.20 = $0.80`); it is an explicit backstop against a
future helper increase above 25 c/kWh, not evidence of a currently binding cap.

`estimated_sale_minutes_max_variant` is the larger exact allocated duration of
the two held prospective sale schedules from §§2.4 and 6, after interval power
caps and partial-final-slot allocation. At the actual buy-start tick, compute the
buy-day budget from §9 and require that duration plus the fixed five-minute
margin. A future-day plan may publish an assumption of zero ordinary minutes,
but it must re-evaluate against actual consumed minutes before it can become a
campaign. Failure is `sell_budget_blocked`; do not acquire a lot whose own held
objective cannot fit the remaining buy-day budget.

The five-minute margin is an explicit approximately one-standard-deviation v1
policy, not a tail guarantee. The reviewed Amber mid-horizon sell-price residual
was about 2.3 c/kWh; in the canonical 15 c/kWh profit-carry case, that shortfall
raises required sale energy from about 2.55 to 3.15 kWh, or about 3.7 additional
minutes at 9.9 kW. Rounding that evidence upward gives five minutes. Replay must
publish the realized extra minutes required by forecast error, the fraction
covered by five minutes, and the tail misses. Changing the accepted coverage
policy or constant requires review; it is not a tuning-only change.

Measured delivery uses a named asymmetric rule:

```text
if observed_grid_attributed_buy_kwh < 3.950:
    measurement_lot_blocked
elif observed_grid_attributed_buy_kwh < 4.000:
    B = observed_grid_attributed_buy_kwh       # accepted measured shortfall
else:
    B = 4.000                                  # first 4 kWh only
    overdelivery_kwh = observed_grid_attributed_buy_kwh - 4.000
```

When a measurement interval crosses 4.000 kWh, prorate that interval's duration,
cost and stored-gain attribution to the exact first-4-kWh boundary. Overdelivery
remains ordinary tranche-ledger energy and can never be claimed, costed or sold
by the campaign. The accepted 0.050 kWh shortfall is booked at its actual `B`,
`C`, `D`, `F` and stored gain; it is not rounded up to 4.000. Any later change to
the target, shortfall tolerance, eight-quantum requirement or $1.00 cap is a
separate position-sizing review and cannot be smuggled in as tuning.

The selected sale quantity is the minimum that meets the variant objective for
that fixed acquired lot. `retained_deliverable_kwh` remains an energy result,
not booked profit and not a ranking numéraire.

## 5. Buy-first campaign and reconciliation invariants

### 5.1 Prospective versus confirmed

The engine publishes two layers:

- **prospective plan** — what a forecast pair would do if both legs occur; and
- **confirmed campaign** — what could be sold only after measured buy evidence.

Invariant:

> No `would_sell_*` output may become true unless the buy is confirmed, the
> campaign inventory remains physically present, the current interval is a
> selected eligible sell interval, and every live safety/reconciliation gate
> passes on this tick.

### 5.2 Campaign lifecycle

1. One open campaign at a time.
2. Buy price must be at or below `brain4_buy_limit`; cheapest eligible buy
   intervals rank first.
3. A campaign expires at the earliest of: 24 hours after buy start, objective
   completion, energy exhaustion, invalid state exceeding the horizon, sell
   horizon end, or operator clear. Expiry never causes a sale.
4. Intervening unlabelled battery discharge reduces campaign stored inventory
   first. This is conservative and prevents phantom retained energy.
5. Completed/expired campaign cash, energy, source ages and reasons remain in
   the audit summary; they are not reused by a new campaign.

### 5.3 Stored-domain physical bound

On every tick:

```text
safe_stored_surplus_kwh = max(
    0,
    current_battery_stored_kwh - protected_floor_kwh
)

protected_floor_kwh = max(
    battery_capacity_kwh * brain4_sell_floor_soc / 100,
    battery_capacity_kwh * fox_min_soc_on_grid / 100
)

campaign_stored_kwh = min(
    campaign_stored_kwh_after_observed_discharge,
    safe_stored_surplus_kwh
)
```

Sale planning then separately requires:

```text
stored_kwh_consumed_by_sale = sell_export_kwh / rte
stored_kwh_consumed_by_sale <= campaign_stored_kwh + ENERGY_TOL
```

The safety projection deliberately puts all RTE loss on discharge. It is more
conservative than `sqrt(rte)` and must remain so until measured SoC drawdown per
exported kWh supports a reviewed one-way model.

### 5.4 Tranche-ledger reconciliation

The campaign book is subordinate to the existing tranche ledger. Before a
campaign sale may be `would_sell`, all must hold:

```text
sensor.brain4_ledger is healthy and fresh
campaign_ledger_basis_aud_per_kwh <= ledger_cheapest_cost + $0.005/kWh
ledger_sellable_kwh_at_this_sell_price >= proposed_sell_kwh
```

The campaign ledger basis is not `C / campaign_stored_kwh`: that would add AC
charge-loss treatment the incumbent tranche ledger deliberately does not book.
It is the stored-gain-weighted import price above, so both sides use the ledger's
same stored-energy convention. This reconciliation basis decides which tranche
the ledger would consume; it never replaces `C / D` in the campaign cash
economics. The `$0.005/kWh` comparison equals the ledger merge tolerance. For
prospective slots, the pure engine must read a
snapshot of the ledger tranches and call the same `sellable_kwh()` rule at each
slot price; it must not apply `sellable_kwh_now` to future prices. At an actual
`would_sell` tick, the fresh `sellable_kwh_now` is valid because it is evaluated
at that current sell price. If campaign
energy is not in the cheapest tranche set, state becomes
`ledger_attribution_conflict`; the campaign may wait or expire but may not claim
that another tranche’s discharge sold campaign energy. Fixture 19 covers this.

## 6. Exact interval pairing

Parse raw Amber current and forecast intervals using real `start_time`,
`end_time`, and duration. `nem_date` is an interval end and is fallback-only.
Do not consume incumbent ranked-window timestamps or assume 30-minute rows.

Candidate construction:

1. Merge the current exact interval with future rows.
2. Normalize the known `:00:01` Amber start offset to the true boundary.
3. Reject malformed, stale, non-numeric, overlap-conflicting, or required-horizon
   gapped rows explicitly.
4. Clip to `now` and the campaign’s 24-hour horizon.
5. Require every selected sell interval to start after the confirmed buy leg.
6. Apply §2.4 price eligibility before sorting or division.
7. Bound sell energy by exact duration, `brain4_discharge_kw`, confirmed campaign
   inventory, ledger reconciliation, and §§8–9 safety constraints.
8. Freeze the selected schedule under §9’s anti-churn contract.

## 7. Solar reservation and charge taper

### 7.1 Dedicated pre-sale solar integral

The design does not consume the uncalibrated solar-sufficiency shadow. The live
engine reads `/config/solcast_solar/solcast.json` directly, as the existing solar
archive/sufficiency scripts already do. It deliberately does **not** reuse
`input_number.brain4_solar_haircut_pct`: that helper is conservative when less
solar causes more grid insurance, while this reservation is conservative when
more solar reduces permitted grid-buy headroom. Reusing the same knob would
reverse its safety meaning and stack a second haircut that the existing
sufficiency engine explicitly rejects. This direct source avoids a Home
Assistant token and avoids treating the current
`sensor.solcast_detail_snapshot_*` attribute — exposed by the API as a
stringified Python representation — as parseable JSON.

Parse `siteinfo.*.forecasts` rows from `period_start`, combining sites by
timestamp. The file also retains historical rows, so discard every row whose
30-minute interval does not overlap `[planned_buy_end, planned_sale_start]`;
history is never part of the integral. Duplicate timestamps inside one site are
an input conflict, while matching timestamps across different sites are summed.
Require `last_updated` to be no older than
`brain4_forecast_max_age_min`, a strictly ordered 30-minute sequence, numeric
literal `pv_estimate10` (P10), `pv_estimate` (P50), and `pv_estimate90` (P90)
values, and complete coverage. Each end is `period_start + 30 minutes`, matching
the integration file and the existing
`SOLAR_SLOT_HOURS = 0.5` contract. Obtain the same-snapshot/as-of Step-3
`profile_kw_median` required by §3.2, split a Solcast row at any local-hour
boundary, and clip every overlap from the planned buy end to the planned sale
start. Calculate battery-bound solar, not gross forecast PV:

```text
CARRY_SOLAR_RESERVE_SOURCE_V1 = "pv_estimate90"
CARRY_SOLAR_RESERVE_MULTIPLIER_V1 = 1.0

gross_p90_solar_kwh = sum(
    max(0, pv_estimate90_kw) * overlap_hours
)

net_surplus_p90_solar_kwh = sum(
    max(0, pv_estimate90_kw - house_load_profile_kw_local_hour)
    * overlap_hours
    * CARRY_SOLAR_RESERVE_MULTIPLIER_V1
)

battery_bound_reserved_solar_kwh = min(
    physical_buy_headroom_kwh,
    net_surplus_p90_solar_kwh
)

solar_adjusted_headroom_kwh = max(
    0,
    physical_buy_headroom_kwh - battery_bound_reserved_solar_kwh
)
```

This is the only Brain4 calculation where a larger assumed solar figure is the
conservative direction: more P90 solar can only preserve or reduce permitted
grid-buy headroom, never increase it. The multiplier is fixed at 1.0 and named
for this engine; any future adjustment must keep it non-negative, retain that
monotonic invariant and receive review. P90 remains conservative for this
narrower quantity because the result is load-net and then capped by physical
headroom; it is no longer treated as gross energy the battery must absorb. The
load term is the already-reviewed Step-3 EV-decontaminated median profile, not an
invented flat scalar and not observed future load.

Pairing solar P90 with load P50 is deliberate policy rather than a uniformly
conservative joint percentile: P90 supplies a high solar reservation, while the
median is the only calibrated, gated Step-3 load profile currently available and
avoids inventing a thin-sample lower-load quantile. The physical-headroom bound
prevents impossible reservation, but lower-than-median realized load can still
make more solar battery-bound than planned. Replay must therefore publish a
lower-load sensitivity derived only from pre-decision residuals, plus realized
solar-reservation error and crowd-out; no tail-confidence claim may be made from
the P90/P50 pairing.

This reserves only P90 solar surplus that could physically enter the battery:
house consumption is served first and total reservation cannot exceed battery
headroom. It does not assert that all forecast PV becomes stored energy. Publish
the literal source key, P10/P50/P90 gross integrals, load-profile method/gates,
pre-headroom net-surplus integral, battery-
bound reservation, multiplier, coverage minutes and adjusted headroom.
Missing/stale rows, invalid load-profile gates, overlap conflicts, non-numeric
PV/load or incomplete coverage to the planned sale state `solar_input_invalid`
and block the buy.

This is a **pre-buy gate only**. Evaluate it once at the prospective buy-start
tick against that plan's `planned_sale_start`, retain the inputs and result as
the campaign's acquisition justification, and do not retroactively invalidate a
confirmed buy when repricing later moves the sale. The buy is then sunk and all
live safety, ledger, reserve and price gates still re-evaluate normally. Publish
the acquisition-time solar window, original planned sale start, actual selected
sale start, the resulting window-length drift and a replayed adjusted-headroom
counterfactual at the later start so the effect is measurable rather than hidden.

The measured v3-review window illustrates both sides of the gate. From 03:00 to
17:00, gross P90 was 34.96 kWh; netting the live Step-3 median profile gives
22.53 kWh before the headroom bound. With 32.00 kWh headroom (a representative
low overnight SoC), reservation is 22.53 kWh and adjusted headroom is 9.47 kWh,
so the fixed 4 kWh campaign starts. With the reviewed live 21.52 kWh headroom,
reservation is capped at 21.52 kWh and the campaign correctly blocks because it
would crowd out battery-bound solar. A gate must prove both outcomes.
Historical as-known replay reads the dedicated
`brain4_solar_forecast_archive` table `SELECT`-only rather than reconstructing a
past forecast from the current file or the stringified snapshot entity.

### 7.2 Charge taper

Flat configured power is not accepted near full SoC. The prospective engine
takes a versioned taper table as input. Build that table read-only from at least
30 retained days of natural/Force Charge observations, using the P10 measured
`sensor.fox_battery_charge` power in 5%-SoC bins, capped above by
`input_number.brain4_charge_kw` and site-grid headroom.

If a starting-SoC bin has fewer than 20 valid active-charge samples, its taper
cap is unknown and the buy is `charge_taper_unknown`, not sized at 9.9 kW. A
high-SoC fixture must prove that flat configured power cannot overstate acquired
energy.

## 8. Reserve safety and bridge ordering dependency

### 8.1 Required end state

Promotion of this design depends on the reviewed and implemented
`refill_opportunity` / `pre_refill_runway_gap` contract in
`bridge-coverage-redesign-plan-20260801.md`. It must not consume today’s
`hours_until_refill` as proof that replenishment completes.

After that dependency lands, the campaign must fail closed for
`unavailable_within_horizon` and `invalid_input`. Policies for
`future_after_dawn` and no-slot conditions must be explicitly approved by the
bridge review before any carry consumer can promote.

### 8.2 Pre-redesign shadow binding

The combined day/overnight gap anticipated by the bridge redesign does not exist
today. Its absence is a first-class `bridge_dependency_blocked` condition for
`would_sell` and promotion; an implementer must not invent
`current_combined_bridge_gap_kwh` or silently substitute a nearby entity.

Before the redesign, an isolated observation shadow may still calculate this
explicitly labelled legacy diagnostic on every proposed sale:

```text
sensor.brain4_data_fresh == True
sensor.brain4_bridge_status == SURPLUS
sensor.brain4_hours_until_refill.selector == "earliest eligible"
legacy_current_bridge_gap_kwh = numeric state of sensor.brain4_bridge_gap_kwh
legacy_current_bridge_gap_kwh <= -1.5

legacy_projected_bridge_gap_kwh =
    legacy_current_bridge_gap_kwh + stored_kwh_consumed_by_sale

legacy_projected_bridge_gap_kwh <= -1.5
post_sale_stored_kwh >= protected_floor_kwh
```

The entity **state** is the binding because it is the current public HA contract;
its `raw_gap_kwh` attribute may be published only as an equality diagnostic and
must not become an alternate fallback. The 1.5 kWh post-sale surplus is
explicit, not inherited through sticky status alone. `capped — no eligible
slot`, a missing selector, non-numeric gap, stale input or unavailable bridge
fails this diagnostic. Publish `legacy_bridge_observation_pass`, but while the
redesigned `pre_refill_runway_gap`/combined contract is absent the canonical
state remains `bridge_dependency_blocked` and neither variant may assert
`would_sell`. Thus economics and confirmation can be observed before the
dependency lands, but the legacy bridge can never be misread as promotion
evidence.

## 9. Anti-churn, hold and budget contract

The campaign schedule inherits the ranked engine’s time controls:

- `MIN_HOLD_MIN = 20`;
- `REENTRY_REFRACTORY_MIN = 20`;
- `HYSTERESIS_MIN = 30` minutes for rank movement;
- `EXIT_PRICE_MARGIN = $0.02/kWh`; and
- the existing day-anchored sell-minute budget
  (`brain4_rank_sell_slots * 30`), including minutes already spent by ordinary
  ranked selling.

At campaign creation, freeze `campaign_budget_day` to the buy-start date in
`Australia/Brisbane` and calculate:

```text
campaign_budget_total_min = brain4_rank_sell_slots * 30
campaign_budget_remaining_min = max(
    0,
    campaign_budget_total_min
    - ordinary_ranked_sell_minutes_on_campaign_budget_day
    - campaign_sell_minutes
)
```

Later ordinary ranked minutes on that same buy day continue to reduce the shared
remainder. Local midnight does not reset or replace the campaign budget, and
ordinary ranked minutes on the next day do not grant it new minutes. A selected
interval is clipped to the exact remaining minutes; it cannot overshoot by one
slot. When the remainder reaches zero before the objective is complete, exit
immediately as terminal `budget_exhausted`, distinct from `expired`, and retain
the buy day plus all ordinary/campaign minute components.

Forecast repricing cannot move a confirmed selected interval during its
20-minute schedule hold. Safety exits — stale/invalid input, negative or
ineligible current price, reserve/ledger failure, export curtailment, campaign
exhaustion, or budget exhaustion — are immediate and never delayed by the hold.
After any actual/simulated sell exit, re-entry waits 20 minutes. A campaign does
not receive a second sell budget at local-day rollover or after restart.

## 10. Proposed shadow surfaces and exhaustive states

One pure engine calculates both views from one immutable input/state snapshot.
Proposed names (not created):

```text
/config/scripts/brain4_carry_shadow.py
/config/brain4_carry_shadow_state.json
/config/packages/brain4_carry_shadows.yaml
sensor.brain4_sale_funds_purchase_shadow
sensor.brain4_profit_carry_shadow
```

States:

| State | Meaning |
|---|---|
| `invalid` | Required market, energy, state, or timestamp input is unusable |
| `no_buy_candidate` | No buy interval passes price and capacity rules |
| `charge_taper_unknown` | Starting-SoC charge capability lacks evidence |
| `solar_input_invalid` | Dedicated pre-sale solar integral cannot be proven |
| `solar_headroom_blocked` | Protected solar consumes the safe buy headroom |
| `measurement_lot_blocked` | Fixed lot is below the 3.950 kWh acceptance floor, a physical cap cannot plan 4 kWh, or derived anchor tolerance cannot meet the measurement contract |
| `cash_exposure_blocked` | Fixed lot would exceed the $1.00 positive acquisition-cost cap; dormant at the live 20 c/kWh buy ceiling and intended as a future-helper-change backstop |
| `sell_budget_blocked` | Remaining buy-day minutes cannot fit the larger variant's held sale duration plus five-minute margin |
| `anchor_cadence_unknown` | Recorder evidence cannot establish the frozen P90 anchor deadline |
| `buy_pending_confirmation` | A possible buy occurred but §3.3 is incomplete |
| `anchor_timeout` | Frozen evidence-derived post-buy anchor deadline passed without confirmation |
| `objective_already_met` | `C + F <= CASH_TOL`; zero sale is required |
| `no_later_sell_candidate` | Confirmed/prospective buy has no eligible later sell |
| `uneconomic` | Eligible rows cannot meet the objective inside deliverable inventory |
| `bridge_dependency_blocked` | Bridge selector/gap/dependency is unavailable or prohibited |
| `reserve_blocked` | Projected sale breaches stored floor or 1.5 kWh interim surplus |
| `ledger_attribution_conflict` | Tranche ledger would consume non-campaign energy first |
| `prospective` | Valid forecast pair; buy not yet confirmed |
| `buy_confirmed` | Campaign confirmed; waiting for held sell schedule |
| `would_sell` | Current held sell interval and every gate pass |
| `completed` | Confirmed objective met; immutable result retained |
| `budget_exhausted` | Buy-day campaign sell-minute budget ended before objective completion |
| `expired` | Campaign horizon, inventory, invalidity, or operator rule ended it |

Common attributes must include:

- `shadow_only: true`, `feeds_decision: false`, `actuation_path: none`;
- version, snapshot/campaign ID, source ages and health reasons;
- exact buy/sell interval rows and eligibility exclusions;
- `B`, `C`, `D`, `F`, `S`, revenue, realized cash, modelled profit and ROI;
- friction convention and charge-throughput sensitivity, spread, price floor,
  tolerances, target/accepted/overdelivered lot energy, anchor total-versus-grid
  attribution evidence and cash cap;
- retained energy with `retained_value_aud: null` and
  `retained_value_booked: false`;
- stored-domain campaign inventory, sale consumption, floor and bridge margins;
- raw/solar-adjusted headroom, literal P90 solar source, raw percentile
  integrals, load-profile gates, net-surplus and battery-bound solar, taper
  bin/sample count/cap;
- ledger cheapest basis, campaign ledger-convention basis, reconciliation result;
- hold/refractory/budget state and immediate safety-exit reason;
- expiry/objective reason; and
- the other variant’s state/profit/retained summary from the same snapshot ID.

## 11. Isolation contract

The first deployment, if separately approved after re-review, is observation
only:

- no service calls and no Home Assistant/Supervisor token;
- Recorder queries are `SELECT` only;
- the engine writes only its dedicated atomic state/summary files;
- no reference from Brain4 decision/reason, apply, economics, inverter/EV
  writers, controller automations, or action dashboards; and
- `would_buy` / `would_sell` are diagnostics, never commands.

Permitted consumers are a passive dashboard, the unified scorecard, and a
dedicated replay/export harness. Any control consumer requires a separate
promotion design, review and explicit owner approval.

## 12. Required fixtures before an isolated package exists

At minimum:

1. Revised fixed-4-kWh 5 c / 15 c canonical fixture for both variants.
2. Full-delivery equivalence with incumbent break-even and profit bars.
3. `sell_price < 0` is filtered before division.
4. `sell_price == friction` is filtered for sale-funded purchase.
5. `friction < sell_price < friction + spread` remains price-floor eligible for
   sale-funded purchase but is filtered before profit accumulation/division;
   demonstrate the two variant-specific reasons.
6. `C + F <= CASH_TOL` yields `objective_already_met`, `S = 0`.
7. Unequal charge/discharge power and a partial final sell interval.
8. Mixed 5/30-minute rows, clipping and normalized `:00:01` starts.
9. Sell-before-buy rejected; forecast-only buy never yields `would_sell`.
10. RTE leaves insufficient deliverable inventory.
11. Stored-domain reserve check; a deliberate stored-vs-AC comparison raises;
    `47 / 100 * 40.32 = 18.9504 kWh` proves the hard-anchor units and omitting
    `/100` raises.
12. `capped — no eligible slot`, missing selector, invalid bridge and stale
    bridge block both variants.
13. Post-sale bridge margin exactly around `-1.5 kWh` and cash/energy tolerance
    boundaries.
14. Solar co-charging during a buy: only the incumbent `grid_share` fraction
    enters `B`, `C` and campaign stored inventory, while the hard anchor is
    compared with total integrated stored gain. At least 1 kWh of solar
    co-charge must not create campaign energy or fail an otherwise reconciled
    total-gain anchor merely because the two quantities differ.
15. Missing raw grid power cannot be replaced by the zero-coercing template.
16. Dedicated `/config/solcast_solar/solcast.json` integral exact overlap,
    multi-site timestamp sum, literal `pv_estimate90` selection, Step-3 load
    alignment, physical-headroom bound, gap/conflict/stale failure, and no
    dependency on the solar-sufficiency shadow, `brain4_solar_haircut_pct` or
    stringified snapshot entity. Increasing any non-negative P90 row must never
    increase permitted buy headroom. The reviewed sunny case must exercise both
    directions: gross P90 `34.96`, load-net `22.53`, headroom `32.00` gives
    adjusted `9.47` and **starts** the 4 kWh lot; headroom `21.52` caps the
    reservation and **blocks** it. A lower-load sensitivity must reserve at least
    as much solar as P50. A later repriced sale start must not undo a confirmed
    buy, but must publish its longer window and adjusted-headroom counterfactual.
17. High starting SoC uses empirical taper; insufficient bin samples block.
18. Forecast repricing moves the optimal final slot but the held schedule does
    not move inside 20 minutes; safety failure still exits immediately. A
    Brisbane-local-midnight campaign retains its buy-day remainder, receives no
    reset, clips the last interval exactly and ends `budget_exhausted` at zero.
    Separately, a late-day prospective buy whose remaining budget is one minute
    short of the larger variant's estimated duration plus five-minute margin is
    `sell_budget_blocked` and never starts. Reproduce the reviewed 2.3 c/kWh
    shortfall as about 3.7 extra minutes at 9.9 kW, round to the five-minute
    policy, and surface rather than suppress a replayed tail miss beyond it.
19. Campaign energy is not the cheapest tranche: ledger conflict blocks sale.
20. Intervening self-use reduces campaign inventory and cannot create energy.
21. Corrupt state, restart restoration, expiry and operator clear.
22. One campaign cannot allocate the same energy or revenue twice.
23. All exact cash identities pass ±$0.005 and energy identities ±0.001 kWh.
24. Safety conversion uses `S / rte`, not `S / sqrt(rte)`.
25. A planned 4 kWh lot at 5 c passes the $1.00 cap with $0.20 exposure; a $1.01
    positive forecast cost blocks without shrinking, while a negative cost does
    not enlarge the lot. Measured `3.949` blocks, `3.950` is accepted and booked
    at actual energy, `4.021` books only the first `4.000` with `0.021` ordinary
    overdelivery, and a prospective `3.999` physical cap cannot plan the lot.
26. Eight 0.4032 kWh quanta give a 3.2256 kWh minimum confirmation signal;
    `soc_quantum + 0.276 * buy_elapsed_hours` must be strictly smaller. A zero-
    gain anchor and a tolerance at/above the signal both fail confirmation. P90
    cadence derivation, insufficient samples, 240-minute ceiling and
    `anchor_timeout` are deterministic; the fixture labels the all-day state-
    change population as deliberately conservative relative to active charging.
27. Replay re-runs central/P10/P90 forecast decisions but propagates every
    resulting schedule against the same recorded load/PV; output is labelled
    decision robustness and never profit confidence.
28. Replay input with float/microsecond timestamps parses without silent row
    loss; zero valid rows, any swallowed parser error, or stage totals that do
    not reconcile to the de-duplicated candidate count fail as
    `insufficient_measurement_evidence`. Direct grid-attributed and total-charge
    distributions remain separately labelled.

## 13. Historical replay and causal-claim boundary

### 13.1 Two explicitly different reports

1. **Observed-eligibility screen:** uses later realized prices to report an
   upper bound. It must be labelled perfect foresight and cannot claim expected
   or achievable profit.
2. **As-known-at-the-time branch replay:** constructs plans only from forecasts
   available at each decision time, confirms buys from recorded measurements,
   and propagates a counterfactual physical branch after the first action.

### 13.2 Physical branch model

At the first counterfactual action, stop reading later recorded SoC. Initialize
stored energy from the last valid pre-action `brain4_fast_soc_kwh`/raw SoC
anchor, then propagate at exact intervals using:

- recorded raw `sensor.fox_load_power` as exogenous house load;
- recorded `sensor.pv_power_fox` as exogenous PV;
- simulated campaign grid charge/export power bounded by site, taper and
  inverter caps;
- the same all-loss-at-discharge RTE convention as §5.3; and
- physical capacity and protected-floor clamps.

The central branch dispatch is explicit. For each interval, set
`net_exogenous_kw = pv_kw - house_load_kw`. Positive net charges the battery up
to headroom and the charge/taper cap; negative net discharges to serve load up
to the discharge cap and protected floor. Campaign grid charge is then added
only in selected buy intervals within the site cap; campaign export is removed
only in selected sell intervals. With the safety convention in §5.3:

```text
stored_next = clamp(
    stored_now
    + (self_use_surplus_charge_kw + campaign_grid_charge_kw) * dt_h
    - (self_use_load_discharge_kw + campaign_export_kw) * dt_h / rte,
    protected_floor_kwh,
    battery_capacity_kwh
)
```

Any power that cannot fit those bounds becomes residual grid import/export; it
does not disappear. This branch replaces later recorded SoC rather than nudging
or validating itself against it.

The physical history is known, so do not perturb it with forecast residuals or
describe any result as a physical/profit confidence interval. Instead run three
**decision scenarios**. At each original decision time, construct central,
P10-residual and P90-residual versions of the load/solar forecasts using only
residual samples preceding that decision, re-run the complete campaign decision
and schedule selection for each, then propagate each selected schedule through
the same recorded raw load/PV physical branch above. This measures whether the
decision and its realized counterfactual result were robust to forecast error at
decision time. Publish `decision_robustness_scenarios`,
`decision_robustness_profit_range_aud` and the residual sample count; explicitly
publish `profit_confidence_interval_aud: null`. If the residual model lacks
coverage, the robustness result is `insufficient_model_evidence`; it must not be
relabelled as physical uncertainty.

Only campaigns whose buy-to-objective horizon is at most 24 hours may receive a
causal-simulated profit. Longer/open campaigns are `observed_eligible_only` and
must not contribute to profit totals.

### 13.3 Event and cluster reporting

An **opportunity event** is one campaign start candidate after de-duplicating
overlapping ticks into the same buy interval. A **cluster** is a maximal sequence
of opportunity events in which no gap between consecutive event starts reaches
48 hours; a gap of at least 48 hours starts a new cluster.

Replay at least 30 retained days and extend the window if needed to include two
clusters. Report aggregate, per-day and per-cluster results for each variant:

- every de-duplicated price candidate, solar-gate survivor, fixed-lot plan,
  pending confirmation, confirmed, completed, expired and no-candidate event;
- a lossless plan-to-confirmation funnel with exactly one terminal result per
  candidate and explicit attrition reason: price, solar headroom, taper, physical
  or site cap, cash, sell budget, charge volume, raw-source gap, attribution,
  anchor reconciliation or anchor timeout;
- the distribution of direct raw-source `grid_attributed_buy_kwh` in qualifying
  cheap windows, the number at or above 3.950 kWh, and the separate total-charge
  proxy; total `sensor.fox_battery_charge` must never be labelled confirmable;
- bought, sold and retained energy;
- acquisition cost, revenue, friction, realized cash, modelled profit and ROI;
- actual-versus-forecast sell price and cancelled/missed sales;
- central/P10/P90 decision-robustness outcomes, each on identical recorded
  physical inputs, and minimum post-sale stored/bridge margin;
- solar reserved/displaced, taper-limited energy and ledger conflicts;
- schedule starts, held changes, safety exits and total simulated mode minutes;
- every prospective-versus-confirmed disagreement, including planned versus
  actual sale start and the solar-reservation window drift defined in §7.1; and
- event count, opportunity-day count and cluster count beside every headline.

An aggregate from a window with fewer than two clusters is descriptive only and
cannot pass the evidence gate. Replay is the authoritative opportunity-frequency
and cluster-distribution evidence; the live phase-A soak does not need to
reproduce a historical cluster count.

Before an isolated package is built, re-run the direct grid-attributed volume
screen above over the retained window and publish its source-row count, non-empty
series assertion, parser-error count, distribution and event funnel. An empty or
partially discarded measurement series is `insufficient_measurement_evidence`,
never a plausible zero. The v4 review's 20-day upper-bound baseline was 3 of 8
solar-surviving days at or above 3.950 kWh of **total** cheap-window charge; the
direct grid-attributed rate can only be equal or lower. That baseline is a reason
to measure the gap, not evidence that the fixed lot already fits natural charging.

## 14. Live shadow soak and promotion gates

After re-review, pure-engine tests, replay, and explicit approval to deploy an
isolated package, **phase A is a measurement-integrity soak**, not a frequency
experiment. Its gate is:

1. at least two confirmed campaigns on distinct dates, each independently
   reconciling the raw grid-share attribution, fast integrator, hard total-gain
   anchor, measured-delivery rule and actual acquisition cost;
2. every prospective event appears in a published plan-to-confirmation funnel
   with exactly one next/terminal state and one primary attrition reason from
   §13.3; no event may disappear into a fallback or aggregate zero;
3. planned versus confirmed counts and the distribution of
   `grid_attributed_buy_kwh` are the primary phase-A output, with charge-volume,
   attribution and anchor failures separated rather than collapsed into
   `measurement_lot_blocked`;
4. restart restoration and engine/file freshness are proven;
5. campaign stored inventory never exceeds safe physical inventory;
6. confirmed forecast plans reconcile to actual price/energy outcomes within
   stated tolerances; and
7. both variants remain shadow-only after the soak.

The old five-confirmation/two-cluster gate would require roughly five to seven
weeks at the reviewed upper-bound yield of three total-charge-qualified days per
20 days, probably longer after grid attribution. That duration is recorded here
so it cannot be mistaken for a 14- or 20-day soak. Phase A has no promised
calendar duration: before deployment, replace that upper bound with the direct
grid-attributed replay rate and publish the implied time-to-two-confirmations.
If the retained window has no directly confirmable 4 kWh events, surface that
fact for a separate position-size decision; do not weaken the lot or anchor
contract inside implementation.

Opportunity frequency, two-cluster coverage and `no_later_sell_candidate`
frequency are replay gates under §13.3. The live phase-A soak proves accounting
integrity, measurement discrimination and honest failure attribution. It does
**not** establish expected return, statistical P&L, opportunity frequency or an
investable position size; P&L remains descriptive at this small event count even
when every identity reconciles.

Before the bridge redesign lands, this is explicitly a **buy-side/plan-only
soak**. §8.2 makes live `would_sell` and `completed` unreachable, so phase-A
evidence cannot validate sale execution, budget exhaustion, end-to-end cash
closure or either variant's completed objective. After the bridge dependency
lands, the sell-side soak must be rerun; at least one natural `would_sell` tick
for each variant and at least one naturally completed campaign are required
before any end-to-end claim or promotion gate can pass. No phase-A counter may
be carried forward as sell-path evidence.

No control promotion is eligible until all of these additionally pass:

- the bridge redesign is reviewed, implemented and proven through its own gates;
- this design receives `PASS` or `PASS_WITH_NOTES` on re-review;
- event/cluster replay and soak gates pass;
- scope audit proves no active decision or writer consumer;
- physical writer ownership remains unchanged; and
- Rich explicitly approves a separate promotion contract and position-size
  review. The fixed 4 kWh measurement lot and $1.00 exposure cap are not
  automatic authority for live trading.

## 15. Settled review decisions

| Question | V5 decision |
|---|---|
| Economic shape | One observed-cost break-even engine, parameterised by spread |
| Former cash-neutral name | Renamed `sale_funds_purchase`; limitations travel with sensor |
| Friction | One full-cycle allowance over campaign deliverable energy; separate `B*f` throughput sensitivity, not booked profit |
| Retained value | Not priced/booked; fixed 4 kWh target with 0.050 kWh measured-shortfall tolerance removes degenerate maximizer |
| Exposure | Positive acquisition cash capped at $1.00; lot blocks rather than shrinking |
| Efficiency | `B*rte` for cash inventory; all loss at discharge (`S/rte`) for safety |
| Buy ceiling | Existing `brain4_buy_limit`; cheapest first |
| Solar | Deliberate P90/P50 policy: literal P90 net of the Step-3 median load profile, then physical-headroom bounded; multiplier 1.0, no second haircut; pre-buy-only, fail closed, monotonic, tested to pass/block, with lower-load and sale-window-drift sensitivities |
| Taper | Recorder-derived P10 table by SoC bin; insufficient data blocks |
| Concurrency | One open campaign |
| Attribution | Exact raw sources plus incumbent `grid_share`; hard anchor validates total gain, grid share separately owns campaign gain; first 4 kWh of overdelivery only |
| Ledger | Campaign sale allowed only when ledger would consume its tranche first |
| Bridge | Redesigned contract is a `would_sell`/promotion dependency; legacy bridge state is observation-only |
| Churn | Ranked-engine hold, refractory and hysteresis; shared budget pinned to buy day with no midnight reset and feasibility checked before campaign start using the evidence-derived approximately one-sigma five-minute margin |
| Replay | As-known forecast decisions, no later recorded SoC, ≤24 h causal horizon, decision-robustness scenarios |
| Evidence | Replay owns event/cluster frequency; phase A owns plan/confirm attrition and measurement integrity with two distinct-date confirmations |
| Promotion | Out of scope without separate reviewed contract and explicit approval |

## 16. Cumulative review-response matrix

V4 independently passed the architecture with notes. The v5 rows below describe
the bounded evidence-plan changes awaiting independent closeout verification.

### 16.1 Original v1 findings

| Finding | Design-v5 disposition |
|---|---|
| P0-1 singular/sign-inverting formula | §2.4 pre-division price filter, positive denominator, explicit clamp and fixtures 3–6 |
| P0-2 degenerate retained-energy objective | §4 fixed 4 kWh measurement lot and $1.00 cash cap; no retained valuation, maximization or shrink-to-fit |
| P0-3 unsound bridge substitution | §8 makes the redesigned bridge a hard `would_sell` dependency; the existing gap is a named legacy diagnostic only |
| P1-4 break-even equivalence hidden | §2.3 leads with exact incumbent algebra and scopes novelty to attribution/quantity |
| P1-5 mixed AC/stored domains | §§3.1 and 5.3 explicit domains and executable cross-domain assertion |
| P1-6 export-only friction/name | §§2.2 and 2.5 full-campaign friction; renamed sale-funded purchase |
| P1-7 unnamed/bias-blind sources | §§3.2–3.3 exact entities, anchor units, bias direction and incumbent `grid_share` |
| P1-8 no anti-churn | §9 inherits hold/refractory/hysteresis and defines buy-day budget rollover; fixture 18 |
| P1-9 unspecified replay branch | §13.2 explicit exogenous load/PV propagation, ≤24 h claim and decision-robustness scenarios |
| P1-10 day-counted evidence | §§13.3–14 explicit event/cluster definition and gates |
| P2-11 optimistic `sqrt(rte)` safety | §5.3 all-loss-at-discharge safety convention; fixture 24 |
| P2-12 incomplete states | §10 includes objective, pending, dependency, anchor, budget and expiry states |
| P2-13 no rounding tolerance | §2.1 defines price/cash/energy tolerances; fixture 23 |
| P2-14 no charge taper | §7.2 Recorder-derived P10 SoC-bin cap; fixture 17 |
| P2-15 ledger reconciliation missing | §5.4 cheapest-tranche/tolerance gate; fixture 19 |
| P2-16 solar source undecided | §7.1 literal Solcast P90 netted by the exact Step-3 load profile and battery-bounded; uncalibrated sufficiency model and second haircut excluded |

### 16.2 V2 re-review findings (`a6dbfa1`)

| Finding | Design-v5 disposition |
|---|---|
| P0-1 fixed lot below measurement floor | §§3.3–4 fix the lot at 4 kWh, require eight SoC quanta, derive tolerance from quantum plus elapsed bias, freeze a trailing-30-day P90+15-minute anchor deadline, and bound exposure at $1.00; fixtures 25–26 |
| P0-2 anti-protective solar haircut / unnamed percentile | §7.1 retains literal `pv_estimate90`, dedicated 1.0 multiplier, no `brain4_solar_haircut_pct`, and the monotonic invariant, now applied to battery-bound rather than gross solar; fixture 16 |
| P1-3 non-existent combined bridge quantity | §8.2 binds the legacy diagnostic to the numeric state of existing `sensor.brain4_bridge_gap_kwh`, forbids attribute/entity substitution, and blocks `would_sell` until the redesigned contract exists |
| P1-4 dimensionally wrong SoC anchor | §3.2 defines `soc / 100 * capacity`, records that `fox_bms_kwh_remaining` is the misnamed capacity constant, and extends fixture 11 |
| P1-5 midnight budget undefined | §9 pins the budget to the Brisbane buy day, forbids rollover/reset overshoot and adds terminal `budget_exhausted`; fixture 18 |
| P1-6 replay band mislabelled | §13.2 perturbs decisions only, holds recorded physics fixed and publishes decision robustness with a null profit-confidence interval; fixture 27 |
| P2-7 row filter stricter than aggregate objective | §2.4 explicitly accepts the safe false negatives and forbids tuning relaxation |
| P2-8 friction on `D`, not `B` | §2.2 states the economic convention and publishes unbooked `B*f` sensitivity |
| P2-9 Solcast literal keys | §§3.2 and 7.1 name `pv_estimate10`, `pv_estimate`, `pv_estimate90` exactly |
| P2-10 soak/P&L semantics | §14 says the small soak proves accounting and frequency, not expected return or investable P&L |
| P2-11 stale all-green matrix | This cumulative matrix carries every review round and labels its dispositions pending independent verification |

### 16.3 V3 re-review findings (`08adc2d`)

| Finding | Design-v5 disposition |
|---|---|
| P0-1 gross P90 solar structurally blocks primary campaign | §§3.2 and 7.1 net literal P90 against the exact Step-3 EV-decontaminated median load profile, cap total reservation by physical headroom, retain monotonicity, and require sunny pass-plus-block fixture 16 |
| P1-2 anchor total vs grid-attributed gain undefined | §3.3 compares the hard anchor with total integrated stored gain only; raw `grid_share` independently proves and owns campaign attribution; solar co-charge fixture 14 |
| P1-3 fixed-lot tolerance / overdelivery undefined | §§3.3–4 add a 0.050 kWh shortfall tolerance, book accepted shortfall at actuals, prorate the first 4.000 kWh of overdelivery and leave excess to the ordinary ledger; fixture 25 |
| P1-4 sell-budget feasibility omitted at start | §4 requires the larger variant's exact held sale duration plus five minutes to fit the live buy-day remainder before campaign creation; fixture 18 |
| P2-5 anchor P90 population | §3.3 explicitly labels all-day state-change gaps as a deliberately conservative overestimate relative to active 4 kWh charging; fixture 26 |
| P2-6 pre-bridge soak cannot exercise sale path | §14 labels phase A buy/plan-only, forbids sell-side claims, and requires a post-dependency sell-side rerun with natural `would_sell` evidence for both variants and a completion |
| P2-7 cash exposure state dormant live | §§4 and 10 state that the $1 cap cannot bind under the live 20 c/kWh buy ceiling and is a backstop for later helper changes |

### 16.4 V4 re-review findings (`f3e9c82`)

| Finding | Design-v5 disposition |
|---|---|
| P1-1 soak gate unreachable at observed confirmation rate | §13.3 makes direct grid-attributed replay authoritative for frequency and requires a non-empty attrition funnel; §14 records the five-to-seven-week equivalent of the old gate and reduces phase A to two distinct-date measurement-integrity confirmations with plan/confirm attrition as its primary output |
| P2-2 five-minute sell-budget margin not evidence-derived | §4 derives the rounded five minutes from the measured ~2.3 c/kWh mid-horizon residual, labels its approximately one-sigma policy coverage, and requires replayed coverage/tail misses |
| P2-3 solar gate re-evaluation unstated | §7.1 explicitly makes the reservation a retained pre-buy justification, not a post-buy veto, and requires planned-versus-actual sale-start/window-drift evidence |
| P2-4 P90-solar/P50-load pairing unjustified and headline unqualified | §§1 and 7.1 state the deliberate central-load policy and its limitation, require lower-load/reservation-error sensitivity, and lead with the joint 49-of-100 / 8-day / 2-cluster result |

## 17. Suggested independent re-review prompt

```text
Perform an independent, adversarial re-review of
docs/brain_v4/paired-carry-shadow-design-20260805.md as revised under
AI-WRITE-SYNC cobalt-quokka-almanac-4726.

Treat docs/brain_v4/paired-carry-shadow-design-review-20260805.md,
docs/brain_v4/paired-carry-shadow-design-rereview-20260806.md and
docs/brain_v4/paired-carry-shadow-design-v3-rereview-20260806.md and
docs/brain_v4/paired-carry-shadow-design-v4-rereview-20260806.md as immutable
predecessor reviews. Verify every row of the revised §16 response matrix against
the actual contracts and source files it cites, especially:
- config/scripts/brain4_ledger.py
- config/packages/brain4_ledger.yaml
- config/scripts/brain4_ranked_engine.py
- config/packages/brain4_self_fund_shadow.yaml
- config/packages/brain4_economics.yaml
- config/packages/brain4_shadow.yaml
- config/scripts/brain4_load_profile.py
- docs/brain_v4/bridge-coverage-redesign-plan-20260801.md

Re-derive §2 from first principles. Challenge the 4 kWh/eight-quantum/$1.00
position contract including shortfall/overdelivery, total-vs-grid anchor split,
dynamic anchor tolerance and timeout, full-campaign friction convention,
battery-bound P90/load-profile solar reservation and its pass/block monotonic
fixture, start-time sell-budget feasibility, ledger conflict rule, hard bridge
dependency, pre/post-bridge soak claims, midnight budget, and decision-robustness
replay. Specifically verify the direct grid-attributed replay funnel, empty-series
failure, frequency/phase-A responsibility split, two-confirmation integrity gate,
five-to-seven-week planning disclosure, sell-budget-margin derivation, pre-buy-
only solar semantics and P90/P50 limitation. Check that the document is
implementable without silently choosing an accounting domain, failure fallback,
position-size rule, bridge substitute or causal claim.

Return PASS, PASS_WITH_NOTES, or FAIL for the design contract only. Rank new or
remaining findings P0/P1/P2, cite exact file/line evidence, and state exact
changes required. Do not implement or deploy the shadow in the re-review
session. Write a new immutable result to
docs/brain_v4/paired-carry-shadow-design-v5-rereview-<AEST-YYYYMMDD>.md and
mirror it under config/docs/brain_v4/ with one shared AI-WRITE-SYNC marker. Do
not overwrite any predecessor review.
```
