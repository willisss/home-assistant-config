# Session Log — FoxESS Counter Bias Verification (scheduled task)

**Timestamp:** 2026-07-19 10:01:26 AEST
**Run type:** automated scheduled task (`fox-counter-bias-48h-check`), no user present.

## Purpose

Verify the corrected FoxESS battery counter deployment (accumulators re-seeded and
`initial:` removed 2026-07-17 ~09:10 AEST) is behaving as designed ~48h post-cutover:
bias sensor growing at the expected ~4.3 kWh/day, accumulators not re-zeroed, friction
and today-corrected sensors sane.

## Data collected

- `sensor.fox_battery_counter_bias_since_cutover_kwh` = **6.71 kWh**, last_updated
  2026-07-18T23:21:00Z UTC = 2026-07-19 09:21 AEST.
- Cutover: 2026-07-17 09:10 AEST (per memory / prior session log).
- Elapsed: 2 days 0h11m = 2.00764 days.
- Implied daily bias rate = 6.71 / 2.00764 = **3.34 kWh/day**.
- `input_number.fox_corrected_charge_total_kwh` = 3053.03 kWh, `initial: null`.
- `input_number.fox_corrected_discharge_total_kwh` = 3789.69 kWh, `initial: null`.
- `sudo docker inspect -f '{{.State.StartedAt}}' homeassistant` = 2026-07-17T10:16:35Z UTC
  = 2026-07-17 20:16 AEST — a restart **after** the 09:10 cutover, matches the restart
  already logged in the 17 Jul end-of-session audit ("RESTART DONE 17 Jul 20:16"). No
  restart since.
- `sensor.fox_battery_charge_today_corrected` = 3.88 kWh, `sensor.fox_battery_discharge_today_corrected` = 4.3 kWh — both plausible non-zero daily values.
- `input_number.brain4_battery_friction_aud_per_kwh` = 0.03 (`initial: 0.03`) — correct,
  matches the 17 Jul tuning, not reverted.
- `sensor.battery_degradation_cost_today_aud` = **0.0** (last_updated 2026-07-18T03:02:42Z,
  ~20h stale relative to the discharge-today sensor it depends on).

## Investigation: degradation cost reading 0.0

Grepped every live reference to `battery_friction_aud_per_kwh` across
`packages/*.yaml`, `templates.yaml`, `automations.yaml`:

- All 7 decision-relevant reads (brain4_economics.yaml, brain4_ledger.yaml,
  brain4_shadow.yaml x2 decision/reason mirrors) correctly read
  `input_number.brain4_battery_friction_aud_per_kwh` = 0.03. **Brain4's actual
  sell/buy economics are unaffected.**
- The lone exception: `templates.yaml:267`, the `battery_degradation_cost_today_aud`
  template, reads `input_number.battery_friction_aud_per_kwh` (no `brain4_` prefix) —
  a legacy/v2-era fossil input_number that still exists, `initial: null`, currently
  **0.0**. That's why the sensor reads 0.0 despite 4.3 kWh of corrected discharge today
  and the real friction knob sitting at 0.03.
- This is a diagnostic-only bug (feeds `sensor.battery_roi_today_aud` and cumulative
  ROI, not any control decision) but it silently understates degradation cost / makes
  ROI look better than reality — same class of near-duplicate-name fossil bug as
  `solar_brain_replacement_margin` vs `brain4_replacement_margin` documented 17 Jul.
  **Not fixed per task instructions (report only, no changes made).**

## Verdict

- **Bias rate PASS**: 3.34 kWh/day falls inside the 3.0–5.5 kWh/day acceptance band
  (task step 3), though on the low side of the ~4.3 kWh/day design expectation. No
  phantom-rate retuning suggested since it's within tolerance — recommend one more
  check in a few days once the sample window is longer than 2 days (short window is
  more sensitive to noise/rounding).
- **Accumulators intact**: both corrected totals sit in the thousands (~3053 / ~3790),
  consistent with the raw registers — confirms the `initial:` removal fix is holding.
- **Restart-survival proof**: the container restarted at 2026-07-17 20:16 AEST, i.e.
  *after* the 09:10 cutover, and the counters are still intact and growing correctly
  now (2 days later) — this is the proof the fix survives restarts, not just idles.
- **New finding (not urgent, not control-affecting)**: `battery_degradation_cost_today_aud`
  reads the wrong (legacy) friction input_number and always shows 0.0 as a result;
  recommend repointing `templates.yaml:267` to `brain4_battery_friction_aud_per_kwh`
  in a future session.

## Actions taken

Read-only verification only, per task instructions. No configuration changes made.
