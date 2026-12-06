# Amber 96200 export schedule record

Timestamp: 2026-11-03 22:21 AEST
AI-WRITE-SYNC: marigold-river-compass-4186
Host/context: Home Assistant intended-state workspace; user-supplied Amber app
screenshots and the immediately preceding read-only Amber API/Home Assistant
verification evidence.
Work Item: https://dev.azure.com/willisss/Home%20Assistant/_workitems/edit/454
Scope: Durable documentation of the verified active 96200 export schedule and
safe planning implications. No Home Assistant configuration, helper, tariff,
controller or physical-device change was authorised or performed.

## Actions performed

- Recorded that the user-provided Amber app views show the active Core plan as
  Energex `96200 - Time of Use` and `96200 - Time of Export`.
- Recorded the app-visible export schedule: summer (Nov–Mar) reward from
  17:00–20:00, displayed as 12c/kWh; non-summer (Apr–Oct) charge from
  11:00–13:00, displayed as -2c/kWh. The views show the same windows for all
  days, weekends/public holidays and holidays.
- Reconciled the rounded app display with the detailed schedule already held
  in `docs/amber-api.md`: 12.20c/kWh reward and -2.21c/kWh charge.
- Added a planning baseline: decisions must use live Amber feed-in prices plus
  existing Brain4 cost, reserve and single-writer safeguards; no calendar-only
  export rule was introduced.

## Privacy and evidence handling

The supplied screenshots include personal account identifiers. They were
reviewed but not copied, named or transcribed into the repository, this log or
the Work Item. The durable record contains only the tariff information needed
for operation and planning.

## Files touched

- Local repository: `docs/amber-api.md`; this session log.
- Remote: mirror of this log at
  `/config/docs/session_logs/20261103_222112_aest__session_log__amber_96200_export_schedule_record.md`.
- Azure Boards: Task 454 created for this documentation.

## Validation evidence

- The active tariff identity is independently consistent with the immediately
  preceding Amber API/Home Assistant verification recorded at 22:08 AEST.
- The documented seasonal export windows and rounded amounts match the
  user-provided Amber app views and the existing detailed schedule.
- The record intentionally adds no fixed tariff schedule to Home Assistant
  control logic.

## Outcome

PASS. The active 96200 export schedule is now documented for future seasonal
export-opportunity analysis without storing sensitive account information or
changing the live system.

## Next actions

When export-policy work is authorised, replay exact five-minute summer and
non-summer feed-in prices before proposing any controller change. Keep the
existing live-price, reserve and sole-writer controls authoritative.
