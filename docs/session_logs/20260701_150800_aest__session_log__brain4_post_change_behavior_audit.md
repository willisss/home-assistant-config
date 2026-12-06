# Session Log

- Timestamp (AEST): 2026-07-01 15:08:00
- Host/context: Local workspace `/Users/rich/Documents/New project` auditing live Home Assistant via `ssh ha`
- Scope: Assess Brain4 behavior after the June 26, 2026 freshness-model and fast-SoC alignment changes

## Actions Performed

1. Reviewed local session-log protocol.
2. Enumerated available live Brain4 CSV export files on the HA host for the post-change period.
3. Chose the clean full-day post-change comparison window as:
   - `2026-06-27` through `2026-06-30`
4. Re-ran the pre-change baseline summary for:
   - `2026-06-19` through `2026-06-25`
5. Computed the post-change summary for:
   - `2026-06-27` through `2026-06-30`
6. Computed per-day stale-hold rates for:
   - `2026-06-26` through `2026-06-30`
7. Split `2026-06-26` at the rollout boundary (`19:45 AEST`) to measure the immediate before/after effect on stale-hold behavior.
8. Attempted a live REST state snapshot for current Brain4 entities; the local HTTP call closed without response, so the audit relies on recorder/export evidence instead.
9. Checked recent HA logs for Brain4/template/FoxESS/Solcast issues; no matching lines were returned in the targeted scan.

## Files Touched

### Local

- `/Users/rich/Documents/New project/docs/session_logs/_mirror_from_ha/20260701_150800_aest__session_log__brain4_post_change_behavior_audit.md` (created)
- `/Users/rich/Documents/New project/docs/SESSION_LOG_PROTOCOL.md` (read)

### Remote

- `/config/brain4_logs/brain4_2026-06-19.csv` through `/config/brain4_logs/brain4_2026-06-30.csv` (read subset used for analysis)
- `/config/docs/session_logs/20260701_150800_aest__session_log__brain4_post_change_behavior_audit.md` (to be created remotely from this mirror)

## Validation Evidence

- Pre-change baseline (`2026-06-19` to `2026-06-25`):
  - total rows: `2117`
  - `SAFE_HOLD_STALE`: `1391` (`65.7%`)
  - decision mix:
    - `Self Use`: `1900`
    - `Force Charge`: `165`
    - `Feed-in First`: `52`
- Post-change full days (`2026-06-27` to `2026-06-30`):
  - total rows: `1295`
  - `SAFE_HOLD_STALE`: `0` (`0.0%`)
  - decision mix:
    - `Self Use`: `1150`
    - `Force Charge`: `120`
    - `Feed-in First`: `25`
- Rollout-day split (`2026-06-26`, boundary `19:45 AEST`):
  - before change:
    - rows: `249`
    - `SAFE_HOLD_STALE`: `141` (`56.6%`)
  - after change:
    - rows: `52`
    - `SAFE_HOLD_STALE`: `0` (`0.0%`)
- Day-level stale-hold rates:
  - `2026-06-26`: `46.8%` overall, but `0.0%` after rollout
  - `2026-06-27`: `0.0%`
  - `2026-06-28`: `0.0%`
  - `2026-06-29`: `0.0%`
  - `2026-06-30`: `0.0%`

## Outcome

`PASS`

Brain4 appears to be behaving materially better since the June 26 changes. The dominant stale-data failure mode has disappeared in the export evidence available after rollout. The most important result is not subtle: stale-safe-hold behavior dropped from 56.6% before the rollout on June 26 to 0% after the rollout that same evening, and remained at 0% across all full post-change days analyzed (June 27-30).

## Next Actions

1. Continue to monitor the next few daily exports to confirm the zero-stale-hold pattern persists.
2. If desired, run a second-stage audit focused on economic behavior quality (for example, whether Force Charge / Feed-in First choices now look more timely).
3. If live entity-state inspection is needed again, use an HA-native authenticated path rather than the failed localhost HTTP attempt from this session.
