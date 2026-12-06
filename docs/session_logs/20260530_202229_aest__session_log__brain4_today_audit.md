# Session Log - Brain4 Today Audit

## Timestamp (AEST)
2026-05-30 20:22:29 AEST

## Host/context
- Local workspace: `/Users/rich/Documents/New project`
- Remote HA host: `ha` / `192.168.1.9`
- Scope: Read-only Brain4 performance audit for 2026-05-30 to approximately 20:22 AEST. Git remote repair intentionally deferred at user request.

## Actions performed
- Verified canonical remote logging path and listed latest session logs.
- Checked current Brain4 controller, gate, inverter, bridge, SoC, prices, and grid state through the live HA interface.
- Queried HA recorder history from 2026-05-30 00:00 AEST for mode, Brain4 decision, bridge status, freshness, gate, shadow mode, controller arm, and retired v2 apply state.
- Queried hourly recorder statistics for battery SoC, grid draw diagnostic, house load, import/export prices, and bridge gap.
- Checked FoxESS daily energy counters and inverter health states.
- Reviewed recent HA logs for Brain4/FoxESS issues.
- No HA configuration, runtime state, documentation, or git changes were made.

## Files touched
- Remote: `/config/docs/session_logs/20260530_202229_aest__session_log__brain4_today_audit.md`
- Local: none.

## Validation evidence
Current live posture:
- `sensor.brain4_data_fresh=True`
- `sensor.brain4_write_gate_open=True`
- `input_boolean.brain4_controller_armed=on`
- `input_boolean.brain4_shadow_mode=off`
- `input_boolean.brain4_cutover_master=on`
- `automation.arbitrage_brain_v2_apply_foxess_mode=off`
- `sensor.brain4_decision=Self Use`
- `select.fox_work_mode=Self Use`
- `sensor.brain4_bridge_status=SURPLUS`
- `sensor.brain4_bridge_gap_kwh=-15.22`
- `sensor.fox_battery_soc=66%`
- `sensor.brain4_fast_soc_pct=65.9%`
- `sensor.brain4_grid_draw_kw=0.01 kW`
- `sensor.brain4_import_price=$0.33/kWh`
- `sensor.brain4_export_price=$0.08/kWh`
- `sensor.fox_connection_status=Connected`
- `sensor.fox_inverter_state=On Grid`
- `sensor.fox_inverter_fault_code=None`

Recorder posture for 2026-05-30:
- Brain4 decision remained `Self Use` all day.
- FoxESS work mode remained `Self Use` all day.
- Bridge status remained `SURPLUS` all day.
- Brain4 data freshness remained `True` all day.
- Brain4 write gate remained `True` all day.
- Brain4 controller remained armed and shadow mode remained off all day.
- Retired v2 apply automation remained off all day.

Daily FoxESS energy counters at approximately 20:22 AEST:
- Solar generation: `22.3 kWh`
- House load: `27.0 kWh`
- Grid consumption: `0.3 kWh`
- Feed-in: `0.0 kWh`
- Battery charge: `10.0 kWh`
- Battery discharge: `20.8 kWh`
- Battery trajectory: approximately `86%` at midnight, overnight low `78%`, daytime high `93%`, current `66%`.

Notes:
- Recent HA logs showed no Brain4/FoxESS failure. Unrelated Adaptive Lighting, Shelly, websocket timeout, and novelty-state log noise exists.
- `sensor.fox_meter_power2` does not exist, so `sensor.brain4_grid_draw_kw` is operating on its documented fallback calculation. Treat that diagnostic cautiously until reconciled against FoxESS daily grid-consumption counters.

## Outcome
PASS_WITH_NOTES

## Next actions
- Continue observing evening battery draw; bridge remains comfortably surplus at the audit point.
- Reconcile `sensor.brain4_grid_draw_kw` fallback semantics against FoxESS grid-consumption counters before relying on it for precise cap behavior analysis.
- Later continue planned Brain4 improvements: solar-aware refill horizon, event-aware flexible loads, wait-for-better-buy, and sell authorization rebuild.
