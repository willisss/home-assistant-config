# Session log — Amber forecast trust replay, 120-day archive (Task 492, read-only)

- **Timestamp:** 2026-11-14 15:20 AEST (analysis 14:30–15:15 AEST)
- **AI-WRITE-SYNC:** indigo-curlew-anchor-2951 (previous observed: ochre-gannet-rudder-4418)
- **Work Item:** Azure Boards Task #492 (User Story #491, Feature #490)
- **Host/context:** Claude Code on Rich's Mac; Recorder SELECT over SSH against the custom
  `amber_forecast_archive` table and `statistics`. No configuration, helper or device change.
  Writes: this log (repo + live mirror) and Task 492/493 comments.
- **Scope:** measure Amber forecast error versus realised price by lead time, time of day and
  channel, to decide how Brain v5 (and Brain4) should trust forecast prices.

## Method

- Source: `amber_forecast_archive` (snapshots every 30 min since 2026-07-18; 629,052 rows,
  120 days). **Timestamps in that table are UTC** (`snapshot_ts` and `slot_ts`); `slot_ts` is
  Amber `nem_date`, the interval END; `actual_now` is the live price at snapshot time.
- Realised price for a 30-min slot = `actual_now` of the snapshot taken inside that slot
  (one 5-min sample per slot). Cross-checked against hourly `statistics` means.
- Pairs: 511,052 (255,526 per channel), horizon >= 30 min, bucketed 1-3h, 3-6h, 6-12h, 12-24h
  and by local time of day (evening 17-21, midday 09-15, night 21-06).
- Scripts and extracts in the session scratch directory, outside the repo.

## Findings

1. **Evening feed-in forecasts are biased high, and the bias grows with lead time.**
   Evening sell slots (17:00-21:00 local), bias = forecast - realised:
   1-3h +1.7 c (MAE 2.5 c); 3-6h +1.7 c; **6-12h +5.5 c (MAE 6.4 c)**; **12-24h +20.0 c**
   (forecast mean 32.1 c against realised 12.0 c). Day-ahead evening forecasts routinely
   predict peaks that do not occur.
2. **Big forecast numbers mostly do not realise at planning lead.** For a forecast made 6-12 h
   ahead of an evening slot: band 25-35 c realised a mean of 19.9 c (26% realised >= 25 c, 31%
   realised < 15 c); band 35-50 c realised 24.5 c (51% >= 25 c); band >= 50 c realised 20.2 c
   (18% >= 25 c). At 1-3 h lead the same bands are trustworthy: 25-35 c realised 25.3 c
   (59% >= 25 c, 3% < 15 c); 35-50 c realised 29.8 c (100% >= 25 c).
3. **Monthly bias at 6-12 h lead, evening sell:** Jul +1.8 c, Aug +1.2 c, Sep +1.4 c,
   **Oct +17.2 c** (forecast 30.1 c, realised 12.9 c), Nov +0.8 c (forecast 22.8 c, realised
   22.0 c). October is the cautionary month: a season of forecast evening spikes that failed.
4. **Realised evening feed-in by month (hourly statistics, 17-20h):** Jul 10.2 c, Aug 10.2 c,
   Sep 9.5 c, Oct 12.9 c, **Nov 21.8 c (33% of hours >= 25 c)**. The reward window genuinely
   began in November.
5. **The buy leg is reliable.** Midday import forecasts (09-15h) at 12-24 h lead are biased
   slightly LOW (-2.0 c, MAE 2.6 c): a forecast 3-8 c slot realised 7.1 c mean; <3 c realised
   3.8 c. Planning a next-morning refill off the forecast is safe within ~2-4 c.
6. **Evening import forecasts share the sell-side bias** (+6.0 c at 6-12 h, +22 c at 12-24 h),
   which matters for Brain4's `expected_replacement_price` only when the refill lands in an
   evening; it normally does not.

## Implications

- **Brain v5:** its 07:26 plan on 14 Nov sold 14.3 kWh at a forecast 40-44 c made ~10 h
  ahead. On this evidence that band realises about 20-25 c. The AUD 3.27 conditional benefit
  is therefore an upper bound; shrinkage is required before any actuation. Recommended
  shape for Task 493: plan long-lead sells on a lead-time-dependent quantile (about P30 of
  realised-given-forecast, e.g. subtract the 6-12 h bias of ~5.5 c and cap the credit for
  forecasts above 35 c), but **execute** on the 1-3 h / current price, which is accurate.
  Brain4's current-price gating is a strength to keep in the v5 request contract.
- **Brain4 Task 485 (replacement refill-point policy):** the buy-side forecast is accurate
  enough to price a next-morning refill from the forecast; the risk sits on the sell side,
  which Brain4 already gates on the live price.
- **Staged cutover plan:** proceed; the sell-only stage should require the current (or
  <= 3 h) feed-in price to clear the bar, not the plan price.

## Files touched

- Local: this log. Remote mirror:
  `/config/docs/session_logs/20261114_152000_aest__session_log__amber_forecast_trust_replay_492.md`.
- Azure Boards: Task 492 closed with findings; Task 493 annotated with the recommended
  shrinkage shape.

## Validation evidence

- 511,052 forecast/realised pairs over 120 slot-days; per-bucket n reported above (minimum
  4,780). UTC offset verified by matching archive `actual_now` at 07:26 UTC (0.252) to the
  Recorder's 17:26 AEST feed-in on 10 Nov, and by the monthly realised means agreeing with
  hourly statistics once shifted.

## Outcome

PASS_WITH_NOTES. Read-only analysis delivered. Not committed (branch
`work-item/480-ranked-window-match` carries PR 43; this log can ride a tidy-up commit).

## Next actions

- Task 493: implement lead-time-dependent price shrinkage in the v5 planner, default off.
- Task 485: run the replacement-policy replay with the buy-side error band from this report.
