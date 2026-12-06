# Session Log - Documentation Audit + `initial:` Reset Fix

- Scope: bring all brain documentation up to date. The audit surfaced live
  breakage which was fixed first (documenting broken state as current would be
  worse than useless).

## Breakage found by the audit (and fixed)

`input_number` helpers with `initial:` do NOT restore state in Home Assistant —
they are forced back to the initial on every restart. ~56 helpers across the
brain packages carry `initial:`. The unexplained 2026-07-15 21:45 restart
silently:
- reverted `brain4_battery_friction_aud_per_kwh` 0.03 -> 0.0 (also making
  `battery_degradation_cost_today_aud` read 0),
- reverted `brain4_solar_haircut_pct` 25 -> 35,
- ZEROED the corrected-counter accumulators (seeded 3011.1/3716.4 -> 0), making
  `fox_battery_counter_bias_since_cutover_kwh` meaningless (3739.99).
Recorder confirmed both knob reverts landed exactly at 21:45.

Fixes:
- `fox_corrected_counters.yaml`: removed `initial:` from the four accumulators
  (`fox_corrected_{charge,discharge}_total_kwh`,
  `fox_corrected_{charge,discharge}_day_start_kwh`) so HA restores them; added a
  comment warning not to re-add it. Re-seeded to the raw registers
  (charge 3035.4 / discharge 3761.3) — effective cutover now 2026-07-17 09:10,
  bias sensor back to 0.0.
- `brain4_shadow.yaml`: `brain4_solar_haircut_pct` initial 35 -> **25**.
- `brain4_economics.yaml`: `brain4_battery_friction_aud_per_kwh` initial
  0.0 -> **0.03**. (For tuning knobs the `initial` IS the effective post-restart
  value, so it must equal the intended setting.)
- Restored both live values; sell bar correctly moved 0.1063 -> 0.1363 with
  friction back in the maths.
- Cost-basis helpers keep `initial:` — benign, the tracker re-anchors on HA start.
- Rescheduled the counter-bias check to 2026-07-19 with the corrected cutover;
  it now also verifies the accumulators survive a restart (the real proof).

check_config valid; input_number reload clean; all 19 documented values
verified against live with zero mismatches.

## Documentation updated

- `docs/brain_v4/CURRENT_STATE.md` — full rewrite. Posture, package map,
  the `initial:` gotcha (§3), a verified knob table, the decision model as
  actually built (hysteresis rule, split-horizon bridge, EV gating, why sells
  correctly rarely fire), EV guard, curtailment, corrected counters, Brain4.1
  shadow + its value-case caveat, verified performance, diagnostics, open items.
- `docs/brain_v4/OPERATING_RUNBOOK.md` — rewritten: dropped the retired
  `arbitrage_brain_v2_snapshot` audit surface, added the recorder-DB pattern +
  AEST timezone trap, HTTPS/self-signed + sudo tee notes, and a "traps that have
  bitten this system" section (initial:, restored-ghost/unique_id, bare
  thresholds flap, don't project instantaneous load, don't gate on forecasts,
  prefer integration entities over raw modbus).
- `docs/SESSION_SYNC_CHECKLIST.md` — step E modernised; dropped
  `brain4_agrees_with_v2` (v2 retired, agreement is meaningless), added bridge/
  overnight sanity, the guards, and the revert-prone tuning knobs.
- Superseded banners added to `docs/brain-handoff.md`,
  `docs/brain-buy-sell-logic.md`, `docs/arbitrage-brain-behaviour.md` (all
  describe the retired v2) and a distinct "historical design spec" banner to
  `docs/brain4-ha-implementation-spec.md` (Brain4 design intent, materially
  changed since).
- `README.md` — doc index points at CURRENT_STATE as the single current
  reference and flags the superseded set.
- Link check: all internal doc links resolve.

## Outcome
PASS — docs now match verified live state; the `initial:` class of silent
reverts is fixed and documented.
