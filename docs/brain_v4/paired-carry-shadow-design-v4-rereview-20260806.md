# Independent re-review — paired-carry shadows design v4

**Reviewing:** `docs/brain_v4/paired-carry-shadow-design-20260805.md` as revised under `amber-wallaby-gyroscope-2649` (commit `9546d83`)
**Immutable predecessor reviews:**
- `paired-carry-shadow-design-review-20260805.md` (`ada701e`) — v1 `FAIL`, 3 P0 / 7 P1 / 6 P2
- `paired-carry-shadow-design-rereview-20260806.md` (`a6dbfa1`) — v2 `FAIL`, 2 P0 / 4 P1 / 5 P2
- `paired-carry-shadow-design-v3-rereview-20260806.md` (`08adc2d`) — v3 `FAIL`, 1 P0 / 3 P1 / 3 P2

**Re-review date:** 2026-08-06
**AI-WRITE-SYNC:** `russet-marlin-cadence-8306`
**Predecessor marker observed:** `amber-wallaby-gyroscope-2649` (commit `9546d83` trailer and its session log)

## Verdict

**PASS_WITH_NOTES** — for the design contract.

All seven v3 findings are closed. No P0 remains. The economic contract, the
measurement contract, the domain separation, the safety ordering and the
isolation boundary are all sound, and — unlike the previous three rounds — I
could not break the specification by re-deriving it or by testing its claims
against live data.

The single P1 is not in the contract but in the **evidence plan**: §14's soak
gate asks for at least five confirmed campaigns across two clusters, and at the
observed rate of qualifying events that is not reachable in the timeframe the
document implies. That is a fixable planning statement, not a logic defect, and
the measurement needed to fix it is supplied below.

Under the document's own rule that implementation waits on P0/P1 resolution, one
short revision to §§13–14 is still required before building. Nothing else blocks.

New findings: **0 × P0, 1 × P1, 3 × P2.** Residual v3 findings: **none.**

---

## Verification of §16.3 (v3 findings)

| v3 finding | Verified |
|---|---|
| **P0-1** gross-PV reservation blocks the primary shape | **Closed.** §7.1 now computes `net_surplus_p90 = Σ max(0, pv_estimate90 − house_load_profile)` then bounds it by `physical_buy_headroom_kwh`. The load term is the reviewed Step-3 EV-decontaminated median profile, invoked with the same as-of snapshot. Verified empirically below: the gate now admits **49 of the 100 qualifying price pairs across 8 days in 2 clusters**, and its median operating point sits at 3.9 kWh against a 4.0 kWh threshold — discriminating, not trivially open or closed. |
| **P1-2** anchor domain unspecified | **Closed, cleanly.** §3.3 introduces `total_integrated_stored_gain_kwh` and states the separation explicitly: the hard anchor validates the fast integrator on total gain including co-incident solar and "is never compared with `campaign_stored_kwh`"; `grid_share` independently owns attribution. Fixture 14 requires ≥1 kWh of solar co-charge to neither create campaign energy nor fail an otherwise reconciled anchor. This is exactly the resolution the review asked for. |
| **P1-3** no tolerance band or over-delivery rule | **Closed.** `BUY_ATTRIBUTION_SHORTFALL_TOL_KWH_V1 = 0.050`; the asymmetric rule blocks below 3.950, books actual `B` between 3.950 and 4.000 without rounding up, and takes only the first 4.000 kWh above it with the crossing interval prorated on duration, cost and stored gain. Over-delivery explicitly stays ordinary tranche-ledger energy. Fixture 25 exercises 3.949 / 3.950 / 4.021 / 3.999. |
| **P1-4** start conditions omit sell-budget feasibility | **Closed.** `campaign_budget_remaining_min >= estimated_sale_minutes_max_variant + SELL_BUDGET_START_MARGIN_MIN_V1 (5)`, evaluated at the actual buy-start tick against §9's buy-day budget, with a named `sell_budget_blocked` state and a fixture one minute short of the threshold. |
| **P2-5** anchor cadence population | **Closed.** §3.3 now states the all-day state-change population deliberately overstates active-buy latency, notes that a 4 kWh charge crosses ~ten quanta and normally updates every few minutes, and requires fixtures to label both the population and the reason. |
| **P2-6** soak cannot exercise the sale path | **Closed, and better than asked.** §14 declares phase A a buy-side/plan-only soak, enumerates what it cannot validate, requires the sell-side soak to be rerun after the bridge lands with at least one natural `would_sell` per variant and one completed campaign, and forbids carrying any phase-A counter forward as sell-path evidence. |
| **P2-7** dormant cash cap | **Closed.** Noted at both §4 and the state table as dormant by construction at the live 20 c/kWh ceiling. |

### Claims tested against live data, not accepted on assertion

- **The §7.1 worked example reproduces.** Recomputed independently from
  `/config/solcast_solar/solcast.json` and the live Step-3 profile:
  gross P90 `34.96 kWh`, net of profile `22.54 kWh`; at 32.00 kWh headroom the
  adjusted headroom is `9.46 kWh` and the lot starts; at the reviewed 21.52 kWh
  headroom the reservation caps and the lot blocks. The document states 34.96 /
  22.53 / 9.47 / blocked. Agreement to 0.01 kWh.
- **Every load-profile gate §3.2 names exists and is satisfiable.** Running the
  builder in the core container returns `ev_subtracted=True`, `ratio_ok=True`,
  `samples_min=6`, `error=None`, `hours_covered=24` and a 24-hour
  `profile_kw_median`. Tested at `--hours` 6/14/18/24: `hours_capped=False`
  throughout, so the design's use of a night-window builder over a 24-hour carry
  window does not silently truncate. This was a specific concern; it is unfounded.

---

## Empirical validation of the repaired solar gate

The v3 review rejected the gross-PV reservation because it blocked the campaign
shape the value case rests on. The correct test of the repair is whether the
gate now admits those opportunities. It does.

**Method.** For each archived price snapshot with `buy <= $0.20`, find the best
realized feed-in price within 24 h clearing `buy/0.88 + 0.06`; take battery SoC
at the buy instant from Recorder; integrate `max(0, pv_estimate90 −
profile_kw_median[local hour])` over the buy→sale window from
`brain4_solar_forecast_archive` (lowest-horizon row per slot); bound by headroom;
require `adjusted_headroom >= 4.000`.

| Result | Value |
|---|---:|
| Qualifying price pairs | 100 |
| …that also pass the v4 solar gate | **49** |
| Distinct surviving days | **8** |
| Clusters (48 h rule, §13.3) | **2** (25–30 Jul, 4–5 Aug) |
| Median adjusted headroom across all 100 | 3.9 kWh (threshold 4.0) |
| Pairs needing more headroom than the battery physically has | 0 of 100 |

Two things follow. The gate is **calibrated**, not merely directionally correct —
its median operating point sits within 0.1 kWh of the decision threshold, so it
separates cases rather than rubber-stamping them. And the survivors satisfy
§13.3's two-cluster replay requirement on the retained window without extension.

---

## P1 — The soak gate is not reachable at the observed rate of confirmable events

§14 requires "at least five confirmed campaigns spanning at least two opportunity
clusters", and §5.2 permits one open campaign at a time, so the ceiling is one
campaign per day. Confirmation additionally requires §3.3 condition 2: measured
grid-attributed AC import reaching at least 3.950 kWh inside a qualifying buy
interval. That is the binding constraint, and it has not been measured.

**Measured.** Integrating `sensor.fox_battery_charge` over the last 20 days,
restricted to intervals where the import price was at or below $0.20:

| Solar-gate surviving day | Cheap-window charge energy |
|---|---:|
| 2026-07-25 | 6.00 kWh ✔ |
| 2026-07-26 | 0.78 kWh ✘ |
| 2026-07-27 | 2.75 kWh ✘ |
| 2026-07-28 | 7.47 kWh ✔ |
| 2026-07-29 | 23.60 kWh ✔ |
| 2026-07-30 | 1.70 kWh ✘ |
| 2026-08-04 | 0.71 kWh ✘ |
| 2026-08-05 | 0.96 kWh ✘ |

**Only 3 of the 8 surviving days reach the 3.950 kWh floor** — and that figure is
an **upper bound**, because `fox_battery_charge` is total charge power while the
design requires the *grid-attributed* fraction via `grid_share`. On days where
the charging was largely solar, the grid-attributed figure is far lower.

So the realistic yield is **at most three confirmable campaigns per 20 days, and
probably fewer**. Reaching five confirmed campaigns across two clusters implies
roughly **five to seven weeks** of soak at the observed rate, assuming the rate
holds — and §14 presents the gate without any indication of that duration. The
document is meticulous about deriving every other constant from evidence; this
gate is the one place where a requirement is asserted without checking that the
world supplies it.

**Required change** — none of these weakens the contract:

1. State the expected soak duration explicitly, derived from a measured
   qualifying-event rate, and re-measure that rate as part of the pre-build
   check rather than discovering it after 20 days.
2. Shift the frequency evidence to **replay**, which can synthesize campaigns
   from retained history without waiting, and reduce the live phase-A gate to a
   measurement-integrity test — e.g. at least two confirmed campaigns proving
   the anchor, attribution and tolerance contracts behave as specified. Phase A
   is already declared buy/plan-only, so this is consistent with its stated
   purpose.
3. Make the **plan/confirm gap** the primary phase-A output: publish, per
   qualifying opportunity, whether it failed on price, solar headroom, charge
   volume, budget or anchor. On this data the dominant blocker is charge volume,
   which is exactly the thing a shadow should surface before anyone commits to a
   position size.
4. Measure grid-attributed (not total) cheap-window charge volume directly — the
   design already names both sources — and re-examine whether a 4.000 kWh lot is
   compatible with observed natural charging. If it is not, the honest options
   are a smaller lot with a correspondingly tighter anchor contract, or accepting
   that phase A mostly reports `measurement_lot_blocked`. Either is defensible;
   silently discovering it during the soak is not.

---

## P2 findings

- **P2-2 — The 5-minute sell-budget margin is the only constant in the document
  not derived from evidence.** §4's `SELL_BUDGET_START_MARGIN_MIN_V1 = 5` guards
  against the realized sale needing more minutes than the prospective plan. At
  the measured Amber feed-in forecast error (~1.7 c at 1 h, ~2.3 c mid-horizon),
  a 2.3 c shortfall at a 15 c planned sale raises required `S` from 2.55 to
  ~3.15 kWh, about +3.7 minutes at 9.9 kW — so 5 minutes covers roughly one
  sigma and not a tail. Derive it from the measured sell-price residual the way
  the anchor tolerance and timeout are derived, or state that one sigma is the
  accepted policy.
- **P2-3 — The solar gate is pre-buy only and is never re-evaluated, which the
  document does not say.** §9 freezes the sale schedule for 20 minutes and
  forecasts reprice; if the selected sale slot moves later, the reservation
  window lengthens and the justification recorded at buy time no longer holds.
  This is a value question, not a safety one, and the buy is sunk — so no gate
  change is needed. State that it is a pre-buy gate, and publish planned versus
  actual sale start so the replay can measure how often the justification drifted.
- **P2-4 — The percentile pairing is unjustified and is not uniformly
  conservative.** §7.1 justifies P90 for solar but says nothing about using the
  **median** load profile against it. In `max(0, pv90 − load50)`, a higher-than-
  median load reserves less solar and permits a buy that does crowd out solar;
  roughly half of days sit on that side. Either pair the upper solar estimate
  with a lower load percentile, or state that the median is deliberate and why
  the combination is acceptable. Related: §1 still cites the 100-pair screen
  without the solar qualification — carry the joint figure (49 of 100, 8 days,
  2 clusters) so the value case in the document matches the gate the document
  now specifies.

---

## What this revision gets right

- The solar repair is the right *quantity*, not just the right sign: household
  consumption is served first and the remainder is capped by what the battery can
  physically absorb. That is what v1 §6 meant and what three revisions failed to
  express. It reproduces to 0.01 kWh and it is calibrated at its threshold.
- §3.3's separation of the anchor check from campaign attribution is the correct
  resolution of a genuinely subtle ambiguity, and the accompanying paragraph
  explains *why* the two quantities may differ rather than merely asserting the
  rule.
- The asymmetric delivery rule is well-judged: accepting a measured shortfall at
  its actual value rather than rounding up, and pushing over-delivery back to the
  ordinary ledger, keeps the campaign book honest in both directions.
- §14's phase-A/phase-B split, with the explicit ban on carrying phase-A counters
  forward as sell-path evidence, closes a gap that would otherwise have let a
  passing buy-side soak be quoted as end-to-end validation.
- Across four revisions the architecture has not moved since v2. Each round's
  defect was strictly downstream of the last fix — arithmetic, then instrument,
  then physical model, and now only the evidence plan. That is convergence.

---

## Validation performed by this review

- Commit `9546d83` inspected before any write: no `*PROTOCOL*` or `*CHECKLIST*`
  file touched and no path outside `docs/` and `config/docs/`, confirming the
  documentation-only claim by path.
- Predecessor marker `amber-wallaby-gyroscope-2649` observed and reported; new
  marker `russet-marlin-cadence-8306` verified absent from the worktree and all
  commit history before the first write. All three predecessor reviews confirmed
  present and unmodified; §17's `-v4-rereview-` filename honoured.
- §2 re-derived; §7.1's worked example recomputed independently and reproduced.
- The load-profile builder was executed read-only in the core container and
  probed at four window lengths to test for silent truncation.
- The joint price-and-solar screen was computed from `amber_forecast_archive`,
  `brain4_solar_forecast_archive`, Recorder SoC history and the live Step-3
  profile. **Method note:** the first run of this screen returned a spurious
  "0 of 100" because `FROM_UNIXTIME` on a float timestamp emits microseconds and
  the parser discarded every SoC row into a bare `except`. The defect was caught
  by an empty-distribution check, corrected with `FLOOR()`, and the screen re-run;
  the 49-of-100 figure is from the corrected run. The failure mode — a silent
  fallback producing a plausible zero — is the same class this project has
  repeatedly recorded, and it is noted here so the number can be trusted or
  re-derived.
- Charge-volume feasibility measured by integrating `sensor.fox_battery_charge`
  over 13,014 samples across 20 days, restricted to sub-20 c price intervals.
- All Recorder, filesystem and script access was read-only. No executable,
  package, helper, automation, actuator or live controller change was made. No
  shadow was implemented or deployed, per §17.
