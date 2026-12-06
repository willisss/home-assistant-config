# Session log: Garage roller door — open on shift-into-gear at home

**Date:** 2026-07-18 (AEST) · **Scope:** automations.yaml only · **Agent:** Claude Code session with Rich

## Change
Added automation id `1784788800001` "Garage - Open when Eva shifts into gear at home" (appended to `/config/automations.yaml`, backup at `automations.yaml.bak_pre_shift_open_20260718`, reloaded via `automation.reload`).

Trigger: `sensor.eva_teslamate_shift_state` from [P, ""] to [D, R].
Conditions: `binary_sensor.teslamate_running` on (retained-MQTT trap), `device_tracker.eva_teslamate_location` home, `cover.door_garage_roller_switch` closed.
Action: `cover.open_cover` on the roller door. Mode single.

## Design evidence (recorder, 18 Jul departure)
- Got in car 09:28:59 (car online, TeslaMate streaming warm ~100 s before shift)
- Shift → D 09:30:45 (sub-second MQTT latency); pulled out ~09:31:05; door travel is ~15 s → automation would have had the door fully open ~5 s before pull-out.
- `user_present` deliberately NOT a condition: it was OFF at the shift moment today (flapped, returned 800 ms after shift) — would have blocked the open.
- `pm_vehicle_likely_in_garage` deliberately NOT a condition: pulse-only (~8 s blips as car passes radar), reads off while car parked in garage.
- Shift vocabulary D and R both observed in recorder (D x15, R x11) before positive string match, per house rule.
- `from: [P, ""]` excludes unknown/unavailable → restart/retained-restore cannot fire it; arriving car already in D generates no matching transition.

## Known limitations (accepted)
- No reliable "car in garage vs driveway" signal exists: if the car is parked in the driveway and shifts into gear, the door opens pointlessly and stays open (no auto-close companion — Rich explicitly declined it this session).
- Existing arrival-side webhook chain untouched; it remains structurally racy (see garage-auto-open analysis).

## Verification
- YAML parse OK (88 automations), entity `automation.garage_open_when_eva_shifts_into_gear_at_home` state `on` after reload, `last_triggered` None (awaiting first real departure).
