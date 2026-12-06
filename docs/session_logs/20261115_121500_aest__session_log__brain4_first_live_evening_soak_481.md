# Session log — Brain4 first live evening after the ranked window fix (Task 481 soak, day 1)

- **Timestamp:** 2026-11-15 12:15 AEST
- **AI-WRITE-SYNC:** cobalt-heron-keel-6183 (previous observed: indigo-curlew-anchor-2951)
- **Work Item:** Azure Boards Task #481 (User Story #479, Feature #478)
- **Host/context:** Claude Code on Rich's Mac; read-only over SSH (decision-log CSV, recorder, Core REST).
- **Scope:** Read-only diagnosis. No configuration, package, helper or live-state change.

## Question

Did the 14 Nov fixes (Task 480 ranked window interval match, deployed 13:39; shadow mode off 13:51) work
on the first live evening?

## Evidence (14 Nov, AEST, from `/config/brain4_logs/brain4_2026-11-14.csv` and the recorder)

| Time | Decision | Note |
|---|---|---|
| 14:35–14:41 | ARB_BUY rank=3 buy=0.081 | First ranked buy ever fired; Force Charge 6 min, ended when the next interval priced at 17 c |
| 16:05–16:26 | BRIDGE_SHORT | Force Charge at 19.4 c, bridge gap 7–14 kWh |
| 17:30–19:35 | BRIDGE_SHORT_BLOCKED_PRICE / SELF_USE | Feed-in 27–30 c, SoC 52→40, **no sell** |
| 19:41–19:50 | RANKED_SELL rank=3 sell=0.295 | **First RANKED_SELL ever**; Force Discharge, export 8.7–9.2 kW |
| 19:50–19:55 | SELF_USE (1 poll) | Interval-boundary false `in_sell_window`; export off ~4 min |
| 19:55–19:57 | RANKED_SELL rank=5 sell=0.289 | Export resumed 8.8 kW |
| 19:57 onward | SELF_USE | SoC 34 reached the sell floor (35); risk gate False from 20:00; price 16–18 c |

- Export energy 19:00–20:00 hour: mean `sensor.grid_export_power_kw` 1.70 kW → about 1.7 kWh at ~29 c ≈ $0.50.
- Realised feed-in (hourly means): 17:00 28.0 c, 18:00 28.7 c, 19:00 29.1 c, 20:00 16.6 c.

## Why the sell ran only 14 minutes

Gate 1 (ranked window match) is fixed and both ranked branches now fire. The evening was then held by
the **dynamic sell floor**, not by `in_sell_window`:

- `sensor.brain4_sell_floor_soc` = dynamic floor (bridge reserve as SoC) + 10 % buffer. It tracks
  `house_load_rolling_kw × hours_until_refill` (+ hot water, EV, allowance, safety).
- 17:00–19:30: hours_until_refill 13.5→11 h (next ≤ 20 c slot is next morning) and rolling load
  1.9–2.7 kW → bridge required 29–41 kWh → sell floor 63–87 %. Actual SoC 52→40 %, so `can_sell` false.
  Bridge status SHORT 17:47–19:30, which also put the branch into BRIDGE_SHORT_BLOCKED_PRICE.
- 19:30–19:50: load fell to 1.1–1.3 kW, bridge required 22→16 kWh, floor 48→35 %, SoC 39 % → sell.
- 19:57: SoC 34 % < floor 35 %. Stop. 20:00: `replacement_risk_acceptable` False and the ranked window
  shrank to 6 slots as the price fell to 16 c.

So the remaining refusal is the bridge-sized floor plus the refill-point policy (Task 485), as predicted
in the 14 Nov trace. With an 11–13 h horizon the floor demands most of the battery at the very hours
the price is highest.

## Today (15 Nov) so far

- Cloudy: PV 2.4–3.8 kW hourly means vs a 39 kWh Solcast day; SoC flat at 25–28 % since 08:00; EV drawing 1–4 kW.
- Buy price 8–11 c since 09:00, `in_buy_window` True, SoC 25 % < target 85 %, yet no buy:
  - RANKED_BUY needs `not bridge_surplus`; bridge is SURPLUS because hours_until_refill is 0.1 h
    (the cheap slot is now), so the bridge requirement is tiny.
  - ARB_BUY needs `replacement × 0.88 − buy − friction ≥ 0.03`: replacement 11.2 c is the current
    cheap slot itself, so the margin is negative. The arbitrage test compares against the next refill,
    never against tonight's 30–36 c sell forecast.
- Tonight's ranked sell window already holds 19:00–20:00 at 30–36 c. At 25 % SoC and a 30 % floor
  nothing will be sold unless the battery charges this afternoon.

## Assessment

PASS for Task 480: both repaired windows match live intervals and actuate (ARB_BUY 14:35, RANKED_SELL
19:41). The export gain was small (~$0.50) because gate 2 (bridge-sized sell floor and refill-point
replacement policy) governs, and because Brain4 has no buy-for-tonight's-sell link (v5 scope).

Boundary note confirmed live: one false `in_sell_window` poll at the 19:50 Amber interval roll cost
about 4 minutes of export and two work-mode writes. Fail-closed, accepted for now; candidate for Task 485/486.

## Files touched

- Local: this log. Remote: mirror at
  `/config/docs/session_logs/20261115_121500_aest__session_log__brain4_first_live_evening_soak_481.md`.

## Rollback

None required (read-only).

## Next actions

- Task 485: replay November evenings with (a) decoupled refill point and (b) lower buy_limit, using
  this evening as the worked case: floor 63–87 % while price 28–30 c.
- Keep soaking Task 481 through 16–17 Nov; tonight is a cloudy-day case (low SoC, high evening price).
