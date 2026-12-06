# Paired-carry pre-build direct grid-attributed volume screen

**Screen date:** 2026-08-06
**AI-WRITE-SYNC:** `saffron-otter-compass-5821`
**Scope:** read-only Recorder and permanent-archive analysis; no shadow, package,
helper, service call, automation, decision consumer or actuator change.

## Outcome

**SCREEN COMPLETE — 4 kWh volume is observed, but sparse.**

The design's direct-volume precondition has now been measured. Two qualifying
event windows exceeded the `3.950 kWh` grid-attributed confirmation floor, but
both occurred on **2026-07-29**, in one opportunity cluster. Under the
one-campaign-per-day rule, the retained 19.21-day window therefore supplies only
one confirmable date.

At that observed rate, two distinct-date phase-A confirmations imply about
**38.4 calendar days (5.5 weeks)**. This is a planning estimate, not a forecast:
the opportunities are clustered and the two volume successes occurred during
one existing `Force Charge` episode.

This establishes that the fixed 4 kWh measurement lot is physically attainable
on this site. It does not show that confirmations will be frequent, does not
validate the hard-anchor conditions, and is not authorization to build.

## Decisive funnel

The cluster gate is named at every material funnel stage, resolving the v5
closeout's P2 clarification in this report.

| Funnel stage | Events | Days | Clusters |
|---|---:|---:|---:|
| Observed-cost price candidates | 100 | 10 | 2 |
| Correct-UTC battery-bound solar survivors | 46 | 6 | 2 |
| De-duplicated solar candidates | 46 | 6 | 2 |
| Raw grid/charge source-valid windows | 46 | 6 | 2 |
| Entire fastest contiguous buy leg remains at or below 20 c/kWh | 43 | 5 | 2 |
| Total charge reaches at least 3.950 kWh | 2 | 1 | 1 |
| **Grid-attributed charge reaches at least 3.950 kWh** | **2** | **1** | **1** |

The three events removed between source-valid and fully-cheap legs crossed above
the buy limit during the contiguous 24.24-minute proxy leg. They are price
attrition, not source gaps. No solar-surviving window intersected an
unknown/unavailable raw grid or charge segment.

The two direct successes were:

| Buy start (AEST) | Buy price | Later realized sell | Total charge | Grid-attributed | Result |
|---|---:|---:|---:|---:|---|
| 2026-07-29 12:26:59 | 3 c/kWh | 20 c/kWh | 4.3992 kWh | 4.3992 kWh | qualifies |
| 2026-07-29 12:56:59 | 3 c/kWh | 20 c/kWh | 4.3993 kWh | 4.3993 kWh | qualifies |

Recorder independently shows `select.fox_work_mode = Force Charge` from
11:59:25 that day. Across the two windows,
`sensor.fox_battery_charge` ranged 10.095–10.891 kW and raw
`sensor.fox_grid_consumption` ranged 12.431–13.858 kW.

## Material correction to the earlier 49-of-100 screen

The earlier 49-event solar result used the right archive rows but the wrong
timezone interpretation.

Both permanent archivers deliberately serialize UTC into timezone-naive MariaDB
`DATETIME` columns:

- `amber_forecast_archive.py` converts the source epoch to UTC before writing
  `snapshot_ts` and `slot_ts`;
- `brain4_solar_forecast_archive.py` similarly writes UTC-naive snapshot and
  slot values.

A direct join proves the storage semantic:

| Archive value | Originating Recorder time |
|---|---|
| `2026-08-06 04:56:47` UTC-naive | `2026-08-06 14:56:47.753175` AEST |

Interpreting the archive value as Brisbane time shifts the opportunity ten hours
earlier. That erroneous interpretation reproduces the old result **exactly**:
49 of 100, 8 days (25–30 July and 4–5 August), 2 clusters. Correct UTC handling
and the design's `planned_buy_end` boundary produce **46 of 100, 6 days
(27–29 July and 4–6 August), 2 clusters**.

Sensitivity confirms this is the cause rather than a threshold accident:

| Timestamp/buy-end treatment | Solar survivors |
|---|---:|
| Wrong: archive naive treated as AEST; solar starts at buy | 49 |
| Correct UTC; solar starts at buy | 45 |
| Correct UTC; solar starts after 4 kWh / 9.9 kW (24.24 min) | 46 |
| Correct UTC; 25- or 30-minute buy-end sensitivity | 46 |

The corrected screen still passes the solar-stage two-cluster requirement, so the
design's architecture and PASS verdict are not overturned. The published
49/100, 8-day headline and the v4 daily charge proxy are superseded by this
report and must not be used for planning.

## Measurement method

The screen freezes the same archive cutoff that reproduces the reviewed 100
observed-price candidates:

- archive interval: 2026-07-18 00:00:00 through
  2026-08-06 04:56:47, both UTC-naive archive values;
- elapsed retained window: 19.2061 days;
- price test: `buy <= 0.20` and later realized
  `sell >= buy / 0.88 + 0.06` within 24 hours;
- fixed-lot proxy duration: `4.000 / 9.9 * 60 = 24.2424 minutes`;
- solar: latest archived P90 curve available as of the buy snapshot, net of the
  gated Step-3 median load profile, integrated from planned buy end to selected
  sale and bounded by physical headroom;
- actual buy measurement: exact event-driven integration using Recorder state
  changes and last-observation-carried-forward;
- total charge:
  `sum(max(0, fox_battery_charge_kw) * dt_hours)`;
- direct design attribution:
  `sum(min(max(0, fox_grid_consumption_kw), max(0, fox_battery_charge_kw)) * dt_hours)`;
- price is rechecked throughout the proxy buy leg; time above 20 c/kWh does not
  contribute.

The archive contains 937 union-distinct source timestamps at the historical
cutoff but 925 distinct buy-source timestamps because buy and sell source sensors
occasionally carry different update epochs. The buy-side population contains 648
cheap snapshots. The exact observed-price candidate count nevertheless
reproduces at 100; the old 937/647 headline mixed archive-union/completeness and
buy-side conventions.

## Distribution and source integrity

Across the 43 fully-cheap, source-valid solar candidates:

| Quantity | Min | P25 | Median | P75 | Max |
|---|---:|---:|---:|---:|---:|
| Total charge kWh | 0.0000 | 0.0597 | 0.3338 | 0.8553 | 4.3993 |
| Grid-attributed kWh | 0.0000 | 0.0018 | 0.0042 | 0.0057 | 4.3993 |

The distribution is not merely low; it is highly concentrated. Most solar-pass
opportunities had effectively no grid-attributed charging, while two adjacent
windows during Force Charge cleared the fixed-lot floor.

Source evidence:

| Source | Rows | Fractional/microsecond timestamps parsed | Parser errors | Invalid state rows in full query |
|---|---:|---:|---:|---:|
| `sensor.fox_grid_consumption` | 36,193 | 36,193 | 0 | 8 |
| `sensor.fox_battery_charge` | 8,733 | 8,733 | 0 | 8 |
| `sensor.amber_general_price` | 4,733 | 4,733 | 0 | 3 |
| `sensor.fox_battery_soc` | 867 | 867 | 0 | 8 |
| `brain4_solar_forecast_archive` | 14,872 | n/a | 0 | n/a |

All required series were non-empty. The load-profile builder returned
`ev_subtracted=true`, `ratio_ok=true`, `hours_capped=false`,
`hours_covered=24`, `samples_min=6`, and no error. Fractional Recorder epochs
were parsed numerically; none was discarded by datetime string parsing.

`insufficient_measurement_evidence` is a replay/report outcome namespace, not a
§10 sensor state. It was not returned: all non-empty and parser assertions passed.

## What this does and does not prove

It proves:

- the site's existing charging can produce at least 3.95 kWh of direct
  design-attributed grid import inside a fastest-lot qualifying window;
- the 4 kWh lot is not categorically incompatible with the instruments or site;
- the likely live phase-A wait is measured in weeks, not days.

It does not prove:

- two distinct-date confirmations — only one date is present;
- hard-anchor reconciliation, stored-gain attribution, ledger compatibility or
  campaign completion;
- a stable opportunity rate or investable profit;
- that raw grid attribution identifies electrons. Per the accepted design,
  whole-site load can make this attribution an upper bound.

## Remaining gates

1. **Explicit owner approval to build** the isolated observation-only shadow.
2. Pure-engine fixtures and replay, including the corrected UTC archive contract.
3. Phase-A live measurement soak: two confirmed campaigns on distinct dates.
4. The reviewed bridge redesign before any sell-side `would_sell` evidence.
5. A later, separate promotion/position-size decision before any control action.

No live posture changed during this screen.
