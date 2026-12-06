# Session log — Task 485 replay: refill-point policy and sell-floor model (Nov 2026 evenings)

- **Timestamp:** 2026-11-15 13:45 AEST
- **AI-WRITE-SYNC:** cobalt-heron-keel-6190 (previous observed: cobalt-heron-keel-6183)
- **Work Item:** Azure Boards Task #485 (User Story #479, Feature #478); feeds Task #486
- **Host/context:** Claude Code on Rich's Mac. Read-only extracts over SSH (recorder states,
  `amber_forecast_archive`, Brain4 decision-log CSVs 1–14 Nov) taken 12:30–12:50 AEST, then
  offline replay. The host became unreachable (SSH and the public web endpoint) at about 12:55
  AEST; a background retry is waiting to pull the overnight-model cross-check and to mirror.
- **Scope:** Documentation and evidence only. No configuration, helper, automation or live-state
  change.

## What was done

1. Pulled: 325k recorder rows (floor, bridge, refill, load, prices, SoC, grid) for 31 Oct–15 Nov;
   22.8k forecast-archive rows for 17:00–22:00 snapshots; 4,406 decision-log rows.
2. Established why the live floor behaves as it does (recorded components at 12 Nov 17:05,
   13 Nov 06:39, 14 Nov 18:30/19:45, 4 Nov, 9 Nov): the floor follows `rolling_load ×
   hours_until_refill` minus a solar credit computed from **today's total** even after sunset.
3. Replayed six combinations (floor model `day`/`night` × refill policy `lim20`/`lim15`/`rel`)
   over 14 evenings with realised prices, realised refill cost and a shortfall check against the
   recorded overnight SoC trajectory. Script: `config/scripts/replay_task485_refill_point.py`.
4. Wrote the decision record `docs/brain_v4/refill-point-and-sell-floor-decision-20261115.md`.

## Headline numbers (net of refill and shortfall, 14 evenings)

| Option | Evenings sold | Net/day | Shortfall nights |
|---|---|---|---|
| current (day floor, limit 0.20) | 7 | $0.50 | 1 (12 Nov, ~7 % at dawn) |
| day floor + sell-relative refill | 12 | $2.01 | 1 |
| **night floor + sell-relative refill (recommended)** | 13 | **$1.72** | **0** |
| night floor + limit 0.15 | 13 | $1.91 | 0 (rejected: shares `buy_limit` with Force Charge) |

## Files touched

- New: `docs/brain_v4/refill-point-and-sell-floor-decision-20261115.md`
- New: `config/scripts/replay_task485_refill_point.py`
- New: this log. Mirror to `/config/docs/session_logs/` pending host reachability (see below).

## Rollback

None required (no live change).

## Outcome

Evidence complete; decision requested from Rich (owner) in the record §6. Task 485 updated on
Boards with the table and the document path.

## Open items

- Mirror of this log and verification of the host were blocked by the outage; the mirror step and
  an overnight-model cross-check (`sensor.brain4_overnight_required_kwh` vs the replay's
  residual-draw median) will be recorded in a follow-up log when the host answers.
- Live Brain4 state during the outage is unknown; its stale-data path is fail-closed (Self Use).
