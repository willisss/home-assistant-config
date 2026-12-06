# Independent re-review — paired-carry shadows design v3

**Reviewing:** `docs/brain_v4/paired-carry-shadow-design-20260805.md` as revised under `copper-koala-isobar-4827` (commit `81306ca`)
**Immutable predecessor reviews:**
- `paired-carry-shadow-design-review-20260805.md` (`ada701e`) — v1 `FAIL`, 3 P0 / 7 P1 / 6 P2
- `paired-carry-shadow-design-rereview-20260806.md` (`a6dbfa1`) — v2 `FAIL`, 2 P0 / 4 P1 / 5 P2

**Re-review date:** 2026-08-06
**AI-WRITE-SYNC:** `slate-numbat-orrery-5138`
**Predecessor marker observed:** `copper-koala-isobar-4827` (commit `81306ca` trailer and its session log)

## Verdict

**FAIL** — for the design contract only. Do not begin implementation.

**All eleven v2 findings are closed.** Several are closed better than asked: the
bridge is now a hard `would_sell` dependency rather than a substitutable gate,
and the replay band has been correctly reconceived as decision robustness with
an explicit `profit_confidence_interval_aud: null`.

One P0 blocks, and it is again a consequence of correctly fixing the previous
one. The solar reservation's **direction** was the v2 defect and is now right.
But fixing the direction removed the 25% haircut that had been masking a
**modelling** error underneath it: §7.1 reserves *gross forecast PV*, not the PV
that would actually have entered the battery. At the literal P90 now specified,
that gross figure exceeds total battery headroom across any daylight-spanning
window — so the overnight-buy / evening-sale shape that produced the entire
value case can never start.

This is the third round in which a correct fix has exposed the next layer down:
wrong arithmetic → wrong instrument → wrong physical model. That is convergence,
not churn. The remaining fix is bounded and does not touch the architecture.

New findings: **1 × P0, 3 × P1, 3 × P2.** Residual v2 findings: **none**.

---

## Verification of §16.2 (v2 findings)

| v2 finding | Claim | Verified |
|---|---|---|
| P0-1 lot below measurement floor | §§3.3–4 | **Closed.** 4 kWh lot; `MIN_CONFIRMABLE_STORED_GAIN = 8 × 0.4032 = 3.2256 kWh`; tolerance derived as `quantum + 0.276 × buy_hours` with a strict `<` against the signal; evidence-derived anchor timeout; $1.00 cash cap. Arithmetic checks out at every charge rate I tested (24 min at 9.9 kW ⇒ tol 0.515 kWh; the inequality correctly binds below ~0.4 kW). Refinements → P1-2, P1-3. |
| P0-2 anti-protective haircut / unnamed percentile | §7.1 | **Closed as to direction and naming** — literal `pv_estimate90`, multiplier 1.0, `brain4_solar_haircut_pct` explicitly excluded with the sign inversion documented. Monotonicity holds. **Introduces this round's P0-1.** |
| P1-3 non-existent combined bridge quantity | §8.2 | **Closed, and strengthened.** Bound to the numeric *state* of `sensor.brain4_bridge_gap_kwh`; `raw_gap_kwh` demoted to an equality diagnostic; `would_sell` hard-blocked as `bridge_dependency_blocked` until the redesign lands. |
| P1-4 dimensionally wrong anchor | §3.2 | **Closed.** `soc / 100 * capacity`, with `fox_bms_kwh_remaining` recorded as the misnamed capacity constant. Fixture 11's arithmetic verified: `47 / 100 × 40.32 = 18.9504` ✓. |
| P1-5 midnight budget | §9 | **Closed.** Budget pinned to the Brisbane buy day, no reset or rollover grant, exact interval clipping, terminal `budget_exhausted` distinct from `expired`. Gap → P1-4. |
| P1-6 replay band mislabelled | §13.2 | **Closed, and better than asked.** Decisions are perturbed, physics held on recorded series, `profit_confidence_interval_aud: null` published explicitly. |
| P2-7…P2-11 | various | **All closed.** The false-negative policy in §2.4 is now stated and protected from tuning; `B*f` sensitivity published unbooked; literal Solcast keys used; §14 states the soak proves accounting and frequency, not return; §16 is relabelled as pending verification. |

§2 re-derived again and the revised §2.5 fixture recomputed independently at the
new lot: `B = 4`, `C = $0.20`, `D = 3.52`, `F = $0.1056`;
sale-funded `S = 0.3056/0.15 = 2.03733`; profit `S = 0.3056/0.12 = 2.54667`,
`modelled_profit = $0.0764`. All correct.

---

## P0-1 — The P90 solar reservation blocks the design's own primary campaign shape

§7.1 reserves solar as a gross forecast integral over `[planned_buy_end,
planned_sale_start]`, and §4 requires `feasible_buy_cap_kwh >= 4.000` where
`solar_adjusted_headroom_cap_kwh` is one of the caps:

```text
reserved_solar_kwh = sum( max(0, pv_estimate90_kw) * overlap_hours * 1.0 )
solar_adjusted_headroom_kwh = max(0, physical_buy_headroom_kwh - reserved_solar_kwh)
```

**Measured against the live Solcast file and live headroom:**

| Window (next local day) | P10 | P50 | **P90 reserved** | Live headroom | `solar_adjusted_headroom` | 4 kWh lot? |
|---|---:|---:|---:|---:|---:|---|
| 03:00 → 17:00 (overnight buy → evening sale) | 23.81 | 34.59 | **34.96 kWh** | 21.52 kWh | **0** | **blocked** |
| 11:00 → 17:00 (midday buy → evening sale) | 15.74 | 21.81 | **21.94 kWh** | 21.52 kWh | **0** | **blocked** |
| 03:00 → 09:00 (pre-dawn only) | 2.33 | 4.04 | 4.28 kWh | 21.52 kWh | 17.24 kWh | starts |

`physical_charge_headroom_kwh = 21.52` read live from
`sensor.brain4_bridge_gap_kwh` at SoC 47%. Total battery capacity is 40.32 kWh,
so **the P90 daylight integral (34.96 kWh) exceeds headroom at any SoC above
about 13%**, and exceeds total capacity outright in summer.

The consequence is structural, not marginal. The only campaign shape that can
start is a pre-dawn buy with a sale before ~09:00 — and the high feed-in prices
that generated the value case are in the **evening** peak (26–29 c on the eight
opportunity days). The design permits only its least valuable shape and blocks
the one it was written for.

**Root cause.** The reservation asks "how much PV is forecast?" when the question
is "how much PV would have *entered the battery* before the sale?" Almost all of
a 35 kWh solar day goes to house load and export; the battery can absorb at most
its headroom, and it discharges to load through the day. v1 §6's original wording
("solar that would otherwise charge the battery") was right; the implementation
has never matched it. The 25% haircut hid this — it was wrong in direction, but
it was also shrinking a number that was far too large to begin with. Fixing the
direction removed the accidental cover.

**Required change:**

1. Reserve **battery-bound** solar, not gross PV. At minimum bound the integral
   by physical headroom and net it against forecast house load over the same
   window:
   `reserved_solar_kwh = min(physical_buy_headroom_kwh, Σ max(0, pv_kw − house_load_kw) × overlap_h)`.
   The house-load term can reuse the Step-3 profile that already feeds
   `brain4_shadow_overnight_load`, or v1 can state a deliberately crude
   conservative stand-in — but it cannot be omitted.
2. Reconsider the percentile *for this narrower quantity*. P90 on
   battery-bound solar is defensible; P90 on gross PV is not, because the
   quantity being bounded is capped by headroom anyway.
3. Keep the monotonicity invariant and the explicit sign-direction paragraph —
   both are correct and should survive verbatim.
4. **Add the fixture that would have caught this:** on a normal sunny forecast
   with a typical overnight SoC, a 4 kWh campaign must be able to start.
   Fixture 16 currently tests overlap, multi-site summing, monotonicity and
   every *failure* mode, but never asserts that the gate can pass. A gate that
   can only block is untested in the direction that matters.

---

## P1 findings

### P1-2 — §3.3 does not say whether the anchor is compared against total or campaign-attributed stored gain, and the two diverge exactly when solar co-charges

§3.3 condition 5 requires "the measured stored-energy gain is at least
`MIN_CONFIRMABLE_STORED_GAIN_KWH`" from a raw anchor delta; condition 6 requires
that gain be "directionally consistent with the integrated stored gain" within
the derived tolerance (~0.515 kWh at 9.9 kW). But §3.2 defines the integrated
quantity as **grid-attributed**:
`campaign_stored_kwh += grid_share_t * max(0, delta_fast_soc_kwh_t)`.

Both readings are defective:

- **If the comparison is against grid-attributed gain:** any solar charging
  during the buy inflates the raw anchor delta but not `campaign_stored_kwh`.
  More than ~0.5 kWh of co-incident solar — about 6 minutes at 5 kW — breaks
  condition 6 and blocks confirmation. Amber's cheapest import windows are
  frequently the midday solar trough, so this would systematically block the
  cheapest buys.
- **If the comparison is against total integrated gain:** condition 5's
  discriminating test is satisfied by *any* 3.2256 kWh of stored gain, including
  solar. It then cannot distinguish "4 kWh grid" from "1 kWh grid + 3 kWh solar",
  which is precisely the discrimination v2-P0-1 was raised to obtain.

**Required change:** state the compared quantity explicitly. The coherent
resolution is to validate the *integrator against the anchor* on total stored
gain (a sensor cross-check), and to rest grid attribution on `grid_share`
separately — then say so, and add a fixture with solar co-charging during the
buy asserting that confirmation still behaves correctly. Fixture 14 covers
`grid_share` entering `B` and `C`; nothing covers the anchor under solar.

### P1-3 — The fixed-lot attribution has no tolerance band and no over-delivery rule

§3.3 condition 2 requires "the complete fixed 4.000 kWh AC-import lot is
grid-attributed; a capacity- or interval-limited partial lot never confirms",
and §4 states "the lot is never shrunk to fit". Taken literally this is
unachievable: `buy_grid_kwh` is a measured integral and will land on 3.987 or
4.021, never 4.000. The document defines `ENERGY_TOL = 0.001 kWh` (§2.1) and is
meticulous about tolerances everywhere else — this gate has none.

The over-delivery case is also undefined. A natural Force Charge at 9.9 kW fills
4.95 kWh in a 30-minute interval, and the shadow has no actuator to stop it
(correctly). The design does not say whether the campaign takes the **first
4.000 kWh** of a larger qualifying charge, or refuses it. Only the first reading
makes the live soak reachable — Force Charge occurred on 18 of the last 20 days,
so qualifying charges are plentiful, but almost none will be exactly 4.000 kWh.

**Required change:** state an explicit acceptance band with a named constant,
state that a campaign attributes the first 4.000 kWh of a larger qualifying
charge (or state the alternative and justify it), and add a fixture for both
under- and over-delivery.

### P1-4 — Campaign start conditions omit sell-budget feasibility

§4 enumerates start conditions carefully — interval charge cap, site grid cap,
physical headroom, solar-adjusted headroom, taper cap, cash cap, anchor-tolerance
inequality — but not the sell-minute budget. §9 pins that budget to the Brisbane
buy day with no midnight reset, so a campaign confirmed late in the day can hold
real acquired energy and then terminate `budget_exhausted` without ever selling.

The required sale is small (≈ 2.55 kWh at 9.9 kW ≈ 15.4 min against a 180-minute
day budget at the live `rank_sell_slots = 6`), and ordinary ranked selling has
never executed, so this does not bind today. It becomes real the moment ranked
sell is promoted, and it pollutes the event count in the interim.

**Required change:** add `campaign_budget_remaining_min >= estimated_sale_minutes`
(with margin) to §4's start conditions, and add a fixture for a late-day campaign
whose budget cannot cover its own objective.

---

## P2 findings

- **P2-5 — The anchor-cadence P90 is derived from the wrong population.** §3.3
  derives `anchor_timeout_min` from "positive gaps between consecutive
  `sensor.fox_battery_soc` state changes" over 30 days. HA records state
  *changes*, so that population is dominated by idle periods when SoC simply is
  not moving — which is why the v2 measurement showed 35.2% of gaps exceeding 30
  minutes. **During an active 4 kWh charge SoC crosses ~10 quanta, so the real
  post-buy cadence is ~2–3 minutes.** The v2 cadence concern therefore largely
  dissolves at the new lot size — worth stating explicitly, since the derived
  timeout is now conservative for a reason the document does not give. Restrict
  the derivation to active-charge periods, or note that the all-day P90
  deliberately overstates the wait.
- **P2-6 — The interim soak cannot exercise the sale path at all.** §8.2 blocks
  `would_sell` until the bridge redesign lands, so `would_sell` and `completed`
  are unreachable, and `budget_exhausted` nearly so. §14 correctly says the soak
  proves accounting and frequency rather than return, but does not say that the
  **entire sell-side path has no live evidence** until the dependency lands. Say
  it where the soak gates are defined, so a passing soak is not later read as
  end-to-end validation.
- **P2-7 — `cash_exposure_blocked` is unreachable at live configuration.**
  4 kWh × the live `brain4_buy_limit` 0.20 = $0.80 < $1.00, so the cap cannot
  bind unless `buy_limit` rises above $0.25. §4 already explains this is a
  deliberate backstop against a later helper change — good — but the state table
  presents `cash_exposure_blocked` without noting it is dormant by construction.
  Note it there, so a future reader does not treat an untriggered state as
  evidence the cap is active.

---

## What the revision gets right

- §8.2 is now the strongest section in the document. Making the redesigned bridge
  a hard `would_sell` dependency, binding the legacy diagnostic to an exact
  entity *state*, explicitly forbidding attribute substitution, and publishing
  `legacy_bridge_observation_pass` while keeping the canonical state
  `bridge_dependency_blocked` — that is a better answer than the review asked
  for, and it removes the whole class of "implementer picks a nearby sensor".
- §13.2's reconception is correct: perturb the *decision*, hold the physics on
  recorded series, publish `decision_robustness_profit_range_aud` alongside an
  explicit null profit-confidence interval. This is the right distinction and it
  is now unambiguous.
- §3.3's derived tolerance is the right shape — `quantum + bias × elapsed` ties
  the constant to the physics that produce it, and the strict inequality against
  `MIN_CONFIRMABLE_STORED_GAIN_KWH` makes the contract self-checking rather than
  asserted.
- §2.4's false-negative policy is now stated as deliberate and protected from
  relaxation as a tuning change — exactly right for a project whose recorded
  failure mode is knobs quietly changing meaning.
- §2.2 publishing `charge_throughput_friction_sensitivity_aud = B * f` unbooked
  is the correct handling of a known modelling limitation: visible, quantified,
  and not folded into profit.
- §9's budget contract closes the day-rollover hole cleanly, including exact
  interval clipping so a selection cannot overshoot by one slot — the specific
  failure the ranked engine hit.

---

## What would make this PASS

1. Reserve battery-bound solar rather than gross PV; bound by headroom, net of
   forecast house load; reconsider the percentile for that narrower quantity;
   keep the monotonicity invariant; add a fixture asserting a campaign *can*
   start on a sunny forecast. *(P0-1)*
2. State whether the anchor is compared against total or grid-attributed stored
   gain, and add a solar-co-charging confirmation fixture. *(P1-2)*
3. Give the 4.000 kWh attribution an explicit tolerance band and an
   over-delivery rule. *(P1-3)*
4. Add sell-budget feasibility to §4's start conditions. *(P1-4)*

P2 items are documentation clarifications and may be folded in; none blocks.

---

## Validation performed by this review

- Commit `81306ca` inspected before any write: touches no `*PROTOCOL*` or
  `*CHECKLIST*` file and no path outside `docs/` and `config/docs/`, confirming
  the documentation-only claim by path inspection.
- Predecessor marker `copper-koala-isobar-4827` observed and reported; new marker
  `slate-numbat-orrery-5138` verified absent from the worktree and all commit
  history before the first write.
- §2 re-derived from first principles; §2.5 recomputed at the new 4 kWh lot.
- The derived anchor tolerance was checked across charge rates from 9.9 kW down
  to the point where the strict inequality binds (~0.4 kW).
- The solar integral was computed directly from
  `/config/solcast_solar/solcast.json` over three candidate campaign windows and
  compared with live `physical_charge_headroom_kwh`.
- Force Charge frequency measured over 20 days from the Recorder to test whether
  qualifying buy intervals exist for the soak (they do — 18 of 20 days).
- All Recorder and filesystem access was read-only.
- No executable, package, helper, automation, actuator or live controller change
  was made. No shadow was implemented or deployed, per §17.

---

## Incidental operational observation — outside review scope

While measuring Force Charge frequency, **2026-07-30 shows 529 distinct
transitions into `Force Charge`** against a baseline of 1–8 per day across the
other nineteen days. The project's own target is fewer than 15 work-mode changes
per day. This is unrelated to the paired-carry design and is not a review
finding, but it looks like an unlogged flapping incident worth a separate look.
