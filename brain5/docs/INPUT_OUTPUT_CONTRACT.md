# Brain v5 input/output contract

Status: **historical outline; superseded by the frozen contract in [DESIGN.md](DESIGN.md)**.
The operator delegated full design and independent shadow installation on
2026-11-13. No live actuation or cleanup is authorised.
Updated: 2026-11-13 AEST.
Owner: Rich. Feature [448](https://dev.azure.com/willisss/Home%20Assistant/_workitems/edit/448),
drafting Task [458](https://dev.azure.com/willisss/Home%20Assistant/_workitems/edit/458).
Requirements: [REQUIREMENTS.md](REQUIREMENTS.md).

This outline makes the unresolved interfaces visible before historical data
collection. Existing Brain4 entity names below are candidates from its versioned
[interface inventory](../brain_v4/BRAIN4_INTERFACE.md), not newly verified v5
sources or permission to connect consumers. No v5 entity IDs are created here.

## Common input rules proposed for review

Every input needs a named owner, unit and sign convention, valid range,
measurement/issue timestamp, receipt timestamp, maximum age, missing/invalid
behaviour and source precedence. All numeric freshness thresholds remain TBD;
the contract cannot be approved while these fields are unresolved.

- Prices: AUD/kWh; import price is positive for a charge, export credit positive
  for revenue. Negative values are valid. Unknown must not become numeric zero.
- Power: kW, with separate positive import/export and charge/discharge meanings;
  do not guess direction from an undocumented signed source.
- Energy: kWh with a stated AC/DC measurement boundary. SoC: percent, 0–100.
- Time: timezone-aware timestamps; Brisbane calendar for seasonal windows.
  Price intervals are half-open `[start, end)` and carry their actual duration.
- Forecasts distinguish issue time, delivery time and availability at a decision.
  Future-known actual data must not stand in for an as-known forecast.
- Source health includes governed source timestamps, not merely the last change
  of an aggregate template sensor. Reject plans beyond their declared expiry.

## Inputs to complete

| Logical input | Candidate existing surface / owner | Required semantics | Pending contract work |
| --- | --- | --- | --- |
| Current import price | `sensor.amber_general_price`; Amber integration | Total import AUD/kWh for an explicit active interval | Tariff inclusion, freshness and interval-validity proof |
| Current export credit | `sensor.amber_feed_in_price`; Amber integration | Total export AUD/kWh; positive is revenue in HA | API-to-HA sign conversion, tariff inclusion and negative-price handling |
| Import/export forecasts | `sensor.amber_general_forecast`, `sensor.amber_feed_in_forecast`; Amber integration | Issue time and exact delivery intervals, price and quality | Full payload contract, overlap/deduplication, gaps, coverage, actual/forecast flags |
| Battery inventory and hardware limits | FoxESS telemetry and inverter; SoC candidate `sensor.fox_battery_soc` | SoC, usable energy, on-grid hardware floor and power/upper limits | Exact preferred fast source, AC/DC boundary, capacity calibration, validity and age |
| Operator reserve | Approved v5 policy | 10% normal minimum; stricter equipment/safety floor wins | Source/owner of the future setting, tolerance and exception policy |
| Site power and load | `sensor.fox_load_power`, `sensor.grid_import_power_kw`, `sensor.grid_export_power_kw`; Fox/site metering | Native load plus separate grid directions; avoid double-counting EV or battery support | Sensor bias, units, source age and separation of household/EV load |
| Site and inverter envelope | Commissioned electrical/export constraints | Import/export ceiling, charge/discharge power, margin and ramp/dwell constraints | Current authority and numeric values; do not inherit stale helper defaults |
| Solar forecast | `sensor.solcast_pv_forecast_forecast_today`, `sensor.solcast_pv_forecast_forecast_tomorrow`; Solcast | Time-resolved generation and forecast issue time, with uncertainty | Curve source, units, calibration and missing-coverage response |
| Household demand outlook | Source TBD | House-only demand over the planning horizon; EV accounted once | Training/issue timing, uncertainty and fallback before reuse of any Brain4 model |
| EV facts and policy demand | Fused EV sources/current guard; candidates `binary_sensor.ev_plugged_fused`, `sensor.ev_smart_target_soc` | Current availability, SoC, unchanged policy, source health and feasible current | Inventory current policy and all Brain4-mode dependencies; no new deadline inferred |
| EV current and site reservation | Existing EV guard; candidate `sensor.ev_effective_charge_current` | Separate guard owns current; runtime hardware maximum and circuit/laundry clamps remain authoritative | Define priority, requested/actual/reserved power and stale coordination response |
| Control posture/readback | Existing apply layer, manual/arm controls and `select.fox_work_mode` | Actual mode, writer ownership and operator authority | Future v5 arm/disarm/handover protocol; safe exit from an active force mode |
| Historical evaluation inputs | Not collected for v5 yet | Tariff/settlement, as-known forecasts, telemetry and service events with provenance | Requires approved requirements and completed contract first |

The existing tariff record and initial Task 445 live orientation are context,
not an approved historical evaluation dataset for v5. In particular, the recorded
October API/HA divergence must be assessed before that period is used later.

## Outputs proposed for the initial observer

These are logical, read-only outputs. Storage format and future entity names
remain TBD. None may be read by a physical writer until a separate, approved
promotion establishes that path.

| Output | Required meaning |
| --- | --- |
| Plan status and quality | Valid/degraded/invalid, with explicit blockers and fallback reason |
| Plan identity and timing | Generation/issue time, evaluated interval, horizon, version and expiry |
| Advisory battery dispatch | Proposed interval mode and charge/discharge kW/kWh; reserve and equipment constraints shown |
| EV coordination view | Existing guard demand and reserved site headroom; no direct charger-current command |
| Inventory path | Expected battery SoC/energy across the horizon, minimum margin and terminal inventory |
| Economic explanation | Expected net spend, price/forecast provenance, losses, uncertainty and selected alternative |
| Baseline comparison | Like-for-like net-spend difference and EV-service/end-energy checks; distinguish forecast from realised results |
| Constraint audit | Reserve, import/export/power limits, freshness and ownership checks; rejected alternatives and reason |

## Physical ownership and degradation decisions

The existing inverter apply layer remains the only writer of inverter mode and
force power. The EV guard retains charger-current and associated policy writes;
the existing curtailment owner retains export-limit writes. V5 does not acquire
any of these outputs during requirements work.

The following proposals need explicit operator review before contract approval:

| Trigger | Proposed contract direction | Still to resolve |
| --- | --- | --- |
| Invalid/stale price or incomplete forecast | Reject new economic actions; report the blocker | Which source degradation permits any bounded fallback |
| Invalid battery/site measurement or insufficient headroom | Reject economic dispatch and allow the current owner's documented safety response | Numeric ages, recovery criteria and mode-specific safe transitions |
| Missing EV coordination data | Do not assume zero EV demand or grant unproven grid headroom | Priority/reservation and independent guard response |
| Manual override/disarm/restart | Explicit operator authority, no stale-plan replay, no frozen unowned force mode | Exact ordering, persisted state and re-arm rules |
| Observer output accidentally connected to an actuator | Treat as a failed isolation/promotion gate | Enforcement and consumer-audit mechanism in later implementation |

Before approval, replace every TBD with an explicit value, source or operator
decision, and define the observable acceptance scenarios. Native Azure Boards
Test Cases will belong to the later User Stories that own those criteria. Their
existence will not authorise physical tests.
