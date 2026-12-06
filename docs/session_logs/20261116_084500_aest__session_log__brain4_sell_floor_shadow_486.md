# Session log — Task 486 Phase A: sell gate 2 shadow deployed, profile sensor fix, first live evidence

- **Timestamp:** 2026-11-16 08:45 AEST (covers the 2026-11-15 ~15:30 deploy and the 2026-11-16 08:37 fix)
- **AI-WRITE-SYNC:** slate-ibis-winch-2741 (previous observed: cobalt-heron-keel-6190)
- **Work Item:** Azure Boards Task #486 (User Story #479, Feature #478); evidence also for Task #481
- **Approval:** Rich approved the Task 485 recommendation in session on 2026-11-15 ("ur recommendation is approved").
- **Host/context:** Claude Code on Rich's Mac. 15 Nov via Tailscale (100.107.223.125, Rich away from home);
  16 Nov via LAN. Template and command_line reloads only; no Core restart by this session.
- **Lane:** Experiment (shadow only). `feeds_decision: false` on every entity. No actuator, helper or
  live-decision change.

## Files

| File | Change | Live md5 after 16 Nov fix |
|---|---|---|
| `config/packages/brain4_sell_floor_shadow.yaml` | new (15 Nov); profile sensor state/unit fixed (16 Nov) | 8812d49b1d7d725bf3e9e53d49db0924 |
| `config/scripts/brain4_residual_draw_profile.py` | new (15 Nov); numeric state, error path (16 Nov) | acfe53fc65add98ef4c6a168bdb7f8d0 |

Live owner/mode: package `1000:1000 600`, script `root 755`. Pre-fix live md5 matched the 15 Nov deploy
(a8d1f93c… / 08509a6a…), so nothing else had changed them. `check_config` valid both times.

## Entities

`sensor.brain4_residual_draw_profile` (command_line, 30 min), `sensor.brain4_residual_draw_reserve_kwh_shadow`,
`sensor.brain4_sell_floor_soc_shadow`, `sensor.brain4_hours_until_refill_shadow`,
`sensor.brain4_expected_replacement_price_shadow`, `sensor.brain4_replacement_risk_acceptable_shadow`,
`sensor.brain4_sell_gate2_shadow` (verdict: would_sell / blocked_floor / blocked_risk / blocked_price / invalid_input).

## Defect found and fixed (16 Nov)

The profile sensor was registered in the entity registry but never entered the state machine (REST 404).
The script returned the string `unavailable` outside the 16:00–23:30 profile window, and the sensor carried
`unit_of_measurement: kWh`; a non-numeric first state on a sensor with a unit prevents the entity being added.
No log line was retrievable in the available window, so this is the probable cause, confirmed by the fix:
state is now the count of clean nights used (always an integer, no unit), errors return 0 with an empty
profile. After `command_line/reload`: state 7, nights 7–13 Nov used, 14–15 Nov excluded (Force Charge).
Profile p75 / median kWh: 17:00 11.5 / 9.4, 19:00 8.6 / 7.8, 21:00 6.3 / 5.8.

Consequence for 15 Nov evening: the reserve shadow ran on its documented fallback (live overnight model only).

## Live evidence, evening 15 Nov (cloudy day, SoC 40 % at 17:00, EV plugged)

| Time | Live branch | Price | SoC | Shadow verdict (floor) |
|---|---|---|---|---|
| 17:06–17:15 | RANKED_SELL rank 5 | 30.6 c | 39.9 → 36.9 % | blocked_floor (41 %) |
| 18:05–18:15 | RANKED_SELL rank 2 | 32.2 c | 34.8 → 30.8 % | blocked_floor (42 %) |
| 18:20–18:26 | HARD_SELL | 35.4 c | 30.3 → 27.8 % | blocked_floor (41 %) |

- Export 3.6 kWh, $1.17 (Fox feed-in compensation). Live sell floor 30 %; the HARD_SELL overshot it by 2.5 pp
  because the apply cadence is 5 min at ~10 kW.
- Overnight: Fox SoC reached its 8 % hardware floor at ~03:00 and sat there to 06:00; `brain4_fast_soc_pct`
  drifted to 2.9 %. Grid import 03:00–06:00 was 0.1 kWh. BRIDGE_SHORT Force Charge 06:21–06:27 at 19.3 c (~1 kWh).
- Net: profitable (~$1.17 − ~$0.20), but the full reserve was consumed; on a warmer night the house would have
  imported at 25–31 c for several hours. This is the 12 Nov replay failure mode occurring live.
- The shadow (night floor 41–42 %) would have blocked all three sales: it earns less on a night like this and
  keeps ~3.6 kWh of reserve. That is the intended trade.

## Other observations (not acted on)

- `select.fox_work_mode` showed sub-second Force Discharge → Self Use blips at every 5-minute mark from 17:20 to
  18:00 while the decision log requested Self Use each time and battery discharge was ~1.1 kW (house load only).
  Looks like an integration read-back, not a real mode change. Candidate for Task 481.
- Shadow replacement price falls back to the current import price when feed-in drops below ~17 c (limit
  `sell × 0.88 − 0.06` has no qualifying slot). Fail-safe direction, as designed.
- The profile excludes a whole night for any Force Charge from 16:00; a pre-17:00 BRIDGE_SHORT charge (14 Nov)
  need not disqualify the 17:00+ slots. Refine in Phase B.

## Rollback

Delete `config/packages/brain4_sell_floor_shadow.yaml` and `config/scripts/brain4_residual_draw_profile.py`
from `/config`, then reload template and command_line entities. No other state to restore.

## Next actions

- Observe tonight (16 Nov), the first evening with the full residual-draw profile, and 17 Nov.
- Phase B cutover after 2–3 evenings, per Task 486. Given last night, Rich may choose to bring the cutover forward.
