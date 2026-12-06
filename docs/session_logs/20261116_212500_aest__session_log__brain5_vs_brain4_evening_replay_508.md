# Session log — Brain v5 shadow vs Brain4 evening replay, 16 Nov 2026 (read-only)

- **Timestamp:** 2026-11-16 21:25 AEST (live reads 20:57–21:15 AEST)
- **AI-WRITE-SYNC:** driftwood-plover-ledger-6143 (previous observed: tamarind-curlew-sextant-2819)
- **Work Item:** Azure Boards Task #508 (child of Story #459), requested by Rich
- **Host/context:** Claude Code on Rich's Mac; live reads over `ssh ha` (Core REST
  GET states/history, `docker exec` read of the `local_brain5_shadow` app's
  `/data/inputs-2026-11-16.jsonl`)
- **Scope:** Rich asked whether we sold tonight and whether Brain v5 would have
  done differently, then asked for a net replay. No configuration, helper,
  controller, app or physical-device change. The only writes are this log
  (repo + live mirror) and Task 508.

## Actions performed

- Read live Brain4 states and 12:00–21:00 history of `brain4_last_action`,
  `brain4_sell_gate2_shadow`, `brain4_sell_floor_soc`,
  `brain4_required_profitable_sell_price`, `brain4_replacement_risk_acceptable`.
- Read 13:50–21:00 history of Amber general/feed-in price, `fox_load_power`,
  PV1–4, `fox_battery_soc`, `fox_grid_consumption`, `fox_feed_in`,
  `select.fox_work_mode`, EV charger power; 15 Nov 21:00–16 Nov 09:00 load/PV
  as an overnight proxy; the current `sensor.amber_general_forecast`.
- Extracted the v5 app's 95 archived snapshots from 13:50 (status, advisory
  mode/kW, central schedule).
- Replayed with a 5-minute battery model (40.32 kWh, 9.9 kW, 5 kW export cap,
  88% round trip split evenly, v5 floor 10%). Script kept outside the repo
  (scratchpad `replay.py`); not versioned.

## Findings

### What happened (Brain4, actual)

- `select.fox_work_mode` was Self Use throughout; no Force Discharge.
  Metered 14:00–21:00: import 0.11 kWh, export 0.00 kWh, cost about $0.03.
- SoC 43% (17.3 kWh) at 14:00, 44% at 17:00, 37% at 20:00, 33% at 21:00.
- Sell gate 2: `blocked_floor` 17:00–20:00. The night sell floor was 54% at
  17:00, falling to 38% at 20:00, above SoC the whole peak; then
  `blocked_price` once feed-in fell to about 12–13c. Correction to the first
  chat answer: SoC was not low; the floor was high.

### What Brain v5 advised (shadow)

- Force Charge most of 14:00–16:50 at about 2–9.6 kW (buy 13–25c).
- Self Use 17:00–17:55; Force Discharge 18:00–19:55 at about 2.5–7 kW
  (feed-in 25–27c); Self Use from 20:00.
- Its 14:00 plan intended about 14.8 kWh export and 8.9 kWh import before 21:00.

### Replay results (14:00–21:00 measured prices/load/PV, plus overnight to 09:00)

| Path | Import kWh | Export kWh | Evening cost | SoC 21:00 | Overnight import |
|---|---|---|---|---|---|
| Brain4 actual (metered) | 0.11 | 0.00 | $0.03 | 13.31 kWh | 0 (forecast) |
| Brain4 modelled Self Use | 0.00 | 0.00 | $0.00 | 11.84 kWh | 0 |
| A: v5 advice as issued | 14.88 | 8.12 | $0.61 | 17.24 kWh | 0 |
| B: v5 14:00 plan open-loop | 14.77 | 14.27 | −$0.83 | 10.68 kWh | 0.32 kWh, $0.05 |

- **A** is pessimistic: each live advisory was computed against the real
  (uncharged) battery, so after charging about 14.9 kWh it sold only about
  7.7 kWh and stranded about 5.4 kWh. Tomorrow 09:00–15:00 forecast buy is
  2.7–3.3c, so stranded energy is worth at most about $0.17. Net about
  **−$0.45 versus Brain4**.
- **B** approximates closed-loop v5 behaviour (it would have seen the fuller
  battery). Net about **+$0.75 versus Brain4**.
- Best estimate: v5 would have been about $0.5–0.8 better tonight, not the
  $1.1–1.8 "conditional benefit" its UI shows. Margin is thin: afternoon buy
  averaged 20.6c, peak sell about 26c; after 88% round trip roughly 5c/kWh.
  The trade is forecast-sensitive; a few cents' miss on either leg erases it.

## Validation evidence and limits

- Model check: modelled Brain4 Self Use ended at 11.84 kWh versus actual
  13.31 kWh (model drains about 1.5 kWh more over 7 h). Both paths share the
  bias, so differences are more reliable than absolutes.
- Two v5 snapshots (14:30, 15:15) were invalid; the previous advice was held.
- Overnight uses last night's load/PV and Amber forecast prices, not actuals.
- First replay run had an averaging bug and a wrong snapshot cutoff; both
  were fixed and rerun before these figures.

## Files touched

- Local: `config/docs/session_logs/20261116_212500_aest__session_log__brain5_vs_brain4_evening_replay_508.md`
- Remote: `/config/docs/session_logs/20261116_212500_aest__session_log__brain5_vs_brain4_evening_replay_508.md`

## Outcome

PASS_WITH_NOTES — read-only analysis complete; estimates carry model and
forecast limits above.

## Next actions

- Optional: rerun tomorrow with actual overnight load/prices to settle the
  overnight leg.
- Consider whether Brain4's 54% night sell floor at 17:00 is too conservative
  on evenings with a ~3c next-day refill window (decision for Rich; would need
  its own Work Item under the AB#485/486 line).
