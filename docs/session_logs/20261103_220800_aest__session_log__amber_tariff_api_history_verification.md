# Amber tariff API and Home Assistant history verification

Timestamp: 2026-11-03 22:08 AEST
AI-WRITE-SYNC: cobalt-maple-sundial-6307
Host/context: Home Assistant intended-state workspace, Amber API, and live Home
Assistant read-only REST history/state queries.
Work Item: https://dev.azure.com/willisss/Home%20Assistant/_workitems/edit/453
Scope: Read-only collection of current Amber tariff/price/usage data and
comparison with Home Assistant Amber sensor history. No tariff, controller,
helper, configuration, or physical-device change was authorised or performed.

## Actions performed

- Read the configured Amber site and confirmed it is active, on Energex tariff
  `96200`, with five-minute `general` and `feedIn` channels. No account,
  token, NMI, or site identifier is recorded here.
- Pulled `/prices/current` and `/prices?previous=48&next=48`. The returned
  general-price interval was `shoulder` / `summer`; the returned one-day window
  contained 265 actual, one current, and 12 forecast five-minute intervals per
  channel.
- Pulled `/usage` in five adjacent windows covering 2026-10-04 through
  2026-11-03. The API rejects a range above seven days (HTTP 422), so no
  over-broad retry was made.
- Deduplicated the overlapping usage responses: each channel has 8,640
  billable five-minute intervals. General usage was 235.512 kWh, $28.38 cost
  and a 12.050 c/kWh weighted price; feed-in was 14.270 kWh and $5.05 credit.
- Queried live Home Assistant history for `sensor.amber_general_price` and
  `sensor.amber_feed_in_price` in five bounded ranges covering the same period,
  then queried both current states. Values are read-only API output stored only
  under `/private/tmp/amber-tariff-live-20261103/`.

## Verification evidence

- Current values agree exactly after units/sign normalisation: Home Assistant
  reported import `0.2061827` AUD/kWh and feed-in `0.1010818` AUD/kWh; Amber
  reported +20.61827 c/kWh import and -10.10818 c/kWh feed-in. The opposite
  feed-in sign is the expected convention difference.
- The API interval classifications observed in usage were `nonSummer` through
  October and `summer` from November. General off-peak applied from 09:00 to
  15:00; summer peak from 17:00 to 20:00. All other observed general intervals
  were shoulder. No `solarSponge` interval was returned.
- Direct timestamp comparison of recorded price state changes found 7,116 of
  7,997 matched general values and 7,774 of 7,992 matched feed-in values
  exactly after normalisation. State history is change-based, so it does not
  expose every repeated five-minute value as a separate state change.
- General-price disagreements (881) are bounded to 2026-10-04 09:00 through
  2026-10-13 20:55 AEST. Feed-in disagreements (218) are bounded to
  2026-10-04 11:00 through 2026-10-14 11:25 AEST. Every subsequently directly
  comparable state change matched the API through the end of the retrieved
  history. This is evidence of a historical divergence, not a current fault.

## Files touched

- Local temporary, ignored data only: `/private/tmp/amber-tariff-live-20261103/`.
- Local repository: this session log only.
- Remote: mirror of this session log at
  `/config/docs/session_logs/20261103_220800_aest__session_log__amber_tariff_api_history_verification.md`.
- Azure Boards: Task 453 created for this investigation.

## Outcome

PASS_WITH_NOTES. Amber currently reports the expected active 96200 tariff
classification and current Home Assistant price sensors agree exactly with the
Amber API. The October historical disagreement should be investigated before
using that slice for billing reconciliation or tariff backtesting. No Home
Assistant operational state was changed.

## Next actions

If a billing-grade comparison is required, obtain the applicable historical
tariff/change notice and reconcile the bounded October divergence with Amber.
Do not alter Brain4 or tariff-related configuration based on this observation
alone.
