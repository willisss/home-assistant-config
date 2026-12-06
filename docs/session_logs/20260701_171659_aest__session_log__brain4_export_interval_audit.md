# Session Log - Brain4 Export Interval Audit

- Timestamp: 2026-07-01 17:16:59 AEST
- Scope: Interval-level audit of export behaviour to distinguish PV-only export from battery-assisted export using live Home Assistant history
- Outcome: PASS_WITH_NOTES

## Summary

Live Home Assistant history was queried for `sensor.fox_feed_in`, `sensor.fox_grid_net_power`, `sensor.fox_invbatpower`, `sensor.pv_power_fox`, `sensor.fox_home_load_power`, `select.fox_work_mode`, `sensor.brain4_effective_desired_mode`, `sensor.brain4_decision`, and `sensor.brain4_reason`.

Two windows were analysed:

- 2026-06-29 10:00-16:00 AEST
- 2026-07-01 13:30-16:30 AEST

Export intervals were classified as:

- `pv_only`: feed-in present while battery discharge was not materially positive
- `battery_assisted`: feed-in present while battery discharge was materially positive

## Findings

### Window: 2026-06-29 10:00-16:00 AEST

- Export points: 167
- PV-only export points: 159
- Battery-assisted export points: 8
- Max feed-in observed: 3.038 kW
- Max battery discharge during an export point: 6.984 kW

Interpretation:

- Most export points were PV-only.
- The battery-assisted points were a small minority.
- Several battery-assisted points occurred while house load was very high, PV was modest, Brain4 decision was `Self Use`, and export was only a few watts above zero. That pattern looks more like battery discharge serving load with trivial residual spill than deliberate battery-export behaviour.

### Window: 2026-07-01 13:30-16:30 AEST

- Export points: 32
- PV-only export points: 27
- Battery-assisted export points: 5
- Max feed-in observed: 1.021 kW
- Max battery discharge during an export point: 0.562 kW

Interpretation:

- Export again appeared mostly PV-only.
- A handful of intervals showed simultaneous export and battery discharge.
- Most of those intervals were very small export values and still aligned with Brain4 `Self Use` intent rather than an explicit export decision.

## Notable Intervals

### Likely incidental residual export while serving load

- 2026-06-29 11:47:00 AEST
  - Feed-in: 0.080 kW
  - Battery discharge: 6.984 kW
  - PV: 0.862 kW
  - Home load: 5.900 kW
  - Work mode: `Self Use`
  - Brain4 decision: `Self Use`

- 2026-06-29 11:55:30 AEST
  - Feed-in: 0.077 kW
  - Battery discharge: 6.757 kW
  - PV: 0.894 kW
  - Home load: 7.465 kW
  - Work mode: `Self Use`
  - Brain4 decision: `Self Use`

These points do not read like intentional battery export. They read like load support with tiny positive net spill.

### One interval worth deeper investigation

- 2026-07-01 13:57:10 AEST
  - Feed-in: 0.914 kW
  - Battery discharge: 0.357 kW
  - PV: 1.839 kW
  - Home load: 0.538 kW
  - Work mode: `Self Use`
  - Brain4 decision: `Self Use`
  - Brain4 reason: `SELF_USE buy=0.11 sell=0.07 soc=94 bridge=SURPLUS`

This interval suggests at least some battery contribution may have coincided with export despite Brain4 still targeting `Self Use`. It is not enough on its own to prove deliberate battery-export arbitrage, but it is the clearest candidate for inverter-mode lag, telemetry timing skew, or inverter-side behaviour that deserves follow-up.

## Cross-check Against Brain4 Intent

- Prior decision-log review showed post-change `Feed-in First` rows were being justified by `SOLAR_SPILL` rather than raw SoC alone.
- During the intervals reviewed here, the control layer was generally still expressing `Self Use` rather than explicit export intent.
- This means the current evidence does **not** support a conclusion that Brain4 is routinely pushing the battery to export for arbitrage.

## Conclusion

Current live-model evidence indicates:

1. Export behaviour is mostly solar spill.
2. Battery-assisted export intervals are rare.
3. Most battery-assisted intervals are tiny and consistent with residual net export while the battery is supporting house load.
4. There is at least one more substantial interval that should be investigated further for mode lag, inverter behaviour, or telemetry alignment.

## Recommended Next Steps

1. Audit mode-change timing around `Self Use` to `Feed-in First` transitions to see if inverter state lags the Brain4 intent sensor.
2. Add a focused check for repeated intervals where:
   - Brain4 decision = `Self Use`
   - battery discharge > 0.2 kW
   - feed-in > 0.5 kW
3. If those events recur, consider an explicit anti-export guard while in `Self Use`.

## Files Touched

- Local mirror: `docs/session_logs/_mirror_from_ha/20260701_171659_aest__session_log__brain4_export_interval_audit.md`
- Remote session log target: `/config/docs/session_logs/20260701_171659_aest__session_log__brain4_export_interval_audit.md`

## Validation

- Live Home Assistant history fetched successfully through Supervisor API on the HA host
- Classification counts generated from live sensor history
- Spot-checked battery-assisted intervals against mode, decision, reason, PV, load, and feed-in values
