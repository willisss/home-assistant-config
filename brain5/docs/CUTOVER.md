# Brain5 cutover design

Status: **Phase 0 live 2026-12-06 (shadow only).** Rich approves each later phase
before it starts.

Phase 0 as built (this differs from the original sketch below):
- Brain5 0.1.4 *pushes* `sensor.brain5_plan` to HA every cycle (its only
  write). Polling wasn't possible because the add-on HTTP API accepts ingress
  only.
- `packages/brain5_handover.yaml` adds `sensor.brain5_mode_held` (the last
  valid mode, held through price gaps), `binary_sensor.brain5_plan_usable`
  (valid within 180 s), `sensor.brain5_vs_brain4` (agree/differ) and
  `input_select.brain_controller` (inert until Phase 1).
- `advisory_actionable` stays false by design. Phase 1 gates on
  `brain5_plan_usable` instead.

## Principle: Brain5 decides, Brain4's apply layer still writes

Brain5 never writes to the inverter itself. The existing
`automation.brain4_apply_foxess_mode` (packages/brain4_apply.yaml) stays the
**only** writer of `select.fox_work_mode` and the force charge/discharge power
numbers. Brain5 becomes a second *decision source* that it can read from.

What that keeps, unchanged:
- arm / shadow-mode / manual-override / Hold gates
- the data-freshness → Self Use fallback
- `brain4_battery_sell_allowed` and `brain4_feed_in_first_validated` gates
- minimum hold time, cooldown, power delta and grid-draw cap
- the single-writer guarantee checked by `brain4_documentation_audit.py`

## Pieces

1. **`sensor.brain5_plan`**, a REST sensor polling the add-on every 60 s
   (`http://local-brain5-shadow:8099/api/status`; confirm the hostname when
   building).
   - state: `advisory_mode` (Self Use / Force Charge / Force Discharge)
   - attributes: `status`, `advisory_actionable`, `advisory_battery_kw`,
     `age_seconds`, `valid_until`, `version`
   - This is read-only and safe to add at any time.
2. **`binary_sensor.brain5_plan_usable`**, true only when all of:
   - `status == observing` and `advisory_actionable` is true
   - `age_seconds < 180`
   - the sensor is available

   Anything else means usable = false, which falls back to Brain4.
3. **`input_select.brain_controller`**: `Brain4` (default) / `Brain5`.
4. **`schedule.brain5_canary`**, a schedule helper limiting when Brain5 may
   drive. Phase 1 is overnight only.
5. **The apply change, the only edit to live logic.** In
   `sensor.brain4_effective_desired_mode`, replace
   `{% set decision = states('sensor.brain4_decision') %}` with:
   - Brain5's `advisory_mode`, if controller = Brain5, the canary schedule is
     on, and `brain5_plan_usable` is on;
   - otherwise `sensor.brain4_decision`, exactly as today.

   Add a `decision_source` attribute (`brain4` / `brain5` / `brain4_fallback`)
   so the logbook shows who decided each change.
6. **Power, phase 1:** keep Brain4's existing charge/discharge kW and caps,
   so Brain5 only chooses the mode. **Phase 3** may pass
   `advisory_battery_kw` through the same caps.

## Rollout

| Phase | What | Exit criteria |
|---|---|---|
| 0 | Deploy Brain5 0.1.3 (wear cost 2c/kWh, solar_scale 0.75). Add the REST sensor and usable flag. Still shadow. | 48 h with usable = true for more than 95% of the time |
| 1 | Controller = Brain5, canary 22:00–06:00 only | 3 nights without a safety block, no unexpected grid import over the cap, and the logbook shows `decision_source` |
| 2 | Canary all day | 7 days. Cost (meters × Amber) vs Brain4's own decision, which keeps computing in parallel |
| 3 | Optional: Brain5 sets battery kW | as Phase 2 |
| 4 | Brain4's decision engine becomes fallback-only. Its shadows retire (see `docs/brain_v4/RETIREMENT_PLAN.md`) | — |

**Rollback at any phase:** set `input_select.brain_controller` to `Brain4`.
This takes effect on the next apply cycle, with no restart.

## Open items before Phase 1
- AB#520: prove below-reserve recovery on a real overnight drain to ≤10% SoC.
- PV strings: there is no fault. PV1 and PV2 swapped labels in Jan 2026, and the
  combined best-hour output is unchanged (about 4.9 kW in Dec 2025 and Dec 2026).
- Solcast site: 6 kW AC, azimuth 0, tilt 10. Actual output is about 75% of P50
  at midday, and only 40–55% at 06:00–07:00 and 16:00. This suggests the real
  orientation or shading differs from the site settings. `solar_scale` is a
  flat stop-gap.
