# Session log — Brain4 evening export gate trace (read-only)

- **Timestamp:** 2026-11-14 12:02 AEST (live reads 08:47–12:02 AEST)
- **AI-WRITE-SYNC:** umber-kestrel-signal-7342 (previous observed: copper-wren-sextant-5140)
- **Work Item:** Azure Boards Task #477 (parent Feature #448), follows Task #471 next action
- **Host/context:** Claude Code on Rich's Mac; live reads over SSH (Core REST GET, one
  Core `/api/template` render, Recorder SELECT). No configuration, helper, controller,
  automation or physical-device change. Writes: this log (repo + live mirror) and Task 477.
- **Scope:** why Brain4 exported nothing on November evenings (17:00–20:00) although
  realised feed-in was 20–35 c/kWh and the sell branches exist.

## Actions performed

- Read the live decision/reason templates in `brain4_shadow.yaml` and the sell gate
  sensors in `brain4_economics.yaml` (ranked sell window, required profitable sell
  price, expected replacement price, replacement risk acceptable, sell floor SoC,
  hours until refill).
- Dumped Recorder history 31 Oct–14 Nov for `sensor.brain4_reason`,
  `sensor.brain4_decision`, every sell-gate input and its attributes, feed-in price,
  SoC and work mode; analysed each 17:00–20:00 window time-weighted.
- Rendered a diagnostic copy of the ranked sell window template on the live Core to
  test its timestamp matching against the current Amber forecast.

## Findings

1. **Gate that refuses every evening: `in_sell_window` on
   `sensor.brain4_ranked_sell_window`.** It was `False` for 100% of every November
   evening, and across 6,248 Recorder rows since 15 Oct neither `in_sell_window` nor
   `in_buy_window` has ever been `True`. The top-6 ranked slots were the evening slots
   (e.g. 17:30–20:00 at 23–27 c), so ranking works; matching does not.
   Cause: Amber's forecast `nem_date` is the interval END (verified: the 5-min slot
   with start 08:55:01 has `nem_date` 09:00; the forecast list never contains a slot
   with `nem_date <= now`). The template tests `slot.nem_date <= now < nem_date + 30 min`,
   i.e. it treats `nem_date` as the START, so the test can never pass. The live render
   returned `any_nem_le_now=0` with all six top slots `match_now=False`.
   Consequence: the RANKED_SELL branch is structurally dead, and so are RANKED_BUY and
   ARB_BUY (same construct in the buy window). The only sell that fired in 30 days was
   HARD_SELL on 12 Nov 17:21 (feed-in 35.2 c ≥ hard limit 0.35), 5.7 minutes.
2. **Second gate behind it: `sensor.brain4_replacement_risk_acceptable`.** With gate 1
   fixed it would still have refused on 7 of 13 evenings (Nov 4–10, 0% true) and part
   of the others (Nov 2: 41%, Nov 12: 62%). `hours_until_refill` picks the EARLIEST
   forecast import slot ≤ `buy_limit` (0.20); on those nights 18–20 c overnight slots
   qualified, so expected replacement was 17–21 c and the required sell price
   (`replacement/0.88 + 0.03 + 0.05`) was 27–32 c against realised 22–25 c. On nights
   when the refill pointed at the next morning (06:30–10:00, 9–14 c) the gate opened
   (Nov 1, 3, 11, 13: 81–100%).
3. Other gates were not the blocker: `profitable_sell` (sell ≥ cost basis bar, 9–16 c)
   was true ~100% of every evening; `cost_basis_valid` on; `battery_sell_allowed` on;
   SoC above the 30% sell floor every evening (17:00 SoC 39–99%); no manual override;
   controller armed, shadow off, data fresh.
4. Mixed 5-minute and 30-minute forecast slots are ranked as equals: six 5-minute slots
   can fill the top-6 and represent 30 minutes of selling, not three hours.

## What changing it would involve

- Gate 1 is a defect fix in `config/packages/brain4_economics.yaml`: match the current
  interval using `start_time`/`end_time` (or `nem_date - duration`) in both ranked
  window sensors, and weight ranking by duration. It changes live Brain4 behaviour on
  the buy side too (RANKED_BUY and ARB_BUY would start firing), so it is a production
  change: own Work Item, path-scoped branch/PR, template reload only, soak evidence.
- Gate 2 is a design decision, not a bug: the 2026-07-17 note deliberately prices
  replacement at the duress refill. Options are lowering `buy_limit` (couples to the
  bridge horizon and the Force Charge ceiling), or decoupling the replacement refill
  point from `buy_limit`. Either needs the counterexample in
  `docs/brain_v4/step6a-retirement-decision-20260801.md` re-read first.
- Lowering `brain4_sell_hard_limit` from 0.35 is the one-helper lever; it bypasses
  ranking but still sits behind gate 2 and the cost-basis bar.

## Files touched

- Local: this log only. Remote: mirror at
  `/config/docs/session_logs/20261114_120200_aest__session_log__brain4_evening_export_gate_trace.md`.
- Azure Boards: Task 477 created under Feature 448, closed with findings comment.
- Query extracts and scripts kept in the session scratch directory, outside the repo.

## Validation evidence

- 174,343 Recorder rows (gate states), 15,211 rows with attributes (16:00–20:00),
  6,248 ranked-window rows since 15 Oct; Recorder server time is AEST.
- Live template render at 12:01 AEST: `candidates=23 n_fc=41 any_nem_le_now=0`.
- Feed-in forecast structure read live: keys include `duration`, `start_time`,
  `end_time`, `nem_date`; 5-min slot start 08:55:01 → `nem_date` 09:00.

## Outcome

PASS_WITH_NOTES. Read-only; findings delivered to Rich. Not committed: branch
`work-item/472-brain5-soak-evidence-fix` carries unrelated pending changes.

## Next actions

- Decide whether to raise a Work Item for the ranked-window timestamp defect (gate 1),
  and separately whether to revisit the replacement refill-point policy (gate 2).
