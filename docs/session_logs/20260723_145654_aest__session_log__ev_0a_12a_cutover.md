# Session log — EV 0–12 A amperage-only cutover

1. **Timestamp (AEST):** 2026-07-23 14:56:54
2. **Host/context:** MacBook repo `/Users/rich/HomeAssistant` to live Home
   Assistant `hassio@192.168.1.9`; live host treated as source of truth.
3. **Scope:** Promote the proven EV modulation law into live control with a hard
   12 A ceiling, use 0 A as pause/stop, and retire `switch.eva_charge` from the
   apply automation. No Brain4 inverter-mode logic was changed.

## Baseline

- Exact live/local SHA-256 parity was confirmed before editing for:
  - `/config/automations.yaml`
  - `/config/packages/ev_charge_guard.yaml`
  - `/config/packages/ev_modulation_shadow.yaml`
- Live baseline while Eva was away:
  - `binary_sensor.ev_plugged_fused=off`
  - TeslaMate actual current/power `0 A / 0 kW`
  - `sensor.ev_effective_charge_current=0`
  - `sensor.ev_shadow_target_amps=0`, branch `away`
  - inactive `number.eva_charge_current=16 A` after unplug renegotiation
  - `select.fox_work_mode=Self Use`
  - apply automation on; apply counter `621`
- The pre-change writer still used `switch.eva_charge` and only wrote the Tesla
  number for positive targets.

## Actions performed

1. Read the Home Assistant best-practices guide plus safe-refactoring,
   automation-pattern, and device-control references.
2. Backed up the three live functional files:
   - `/config/automations.yaml.bak_pre_ev_0a_12a_cutover_20260723_1450`
   - `/config/packages/ev_charge_guard.yaml.bak_pre_ev_0a_12a_cutover_20260723_1450`
   - `/config/packages/ev_modulation_shadow.yaml.bak_pre_ev_0a_12a_cutover_20260723_1450`
3. Promoted `sensor.ev_shadow_target_amps` as the control-law input while
   retaining its historic entity ID to avoid an entity migration.
4. Added a hard 12 A clamp in both the control law and
   `sensor.ev_effective_charge_current`.
5. Rebuilt automation `1778531474733` as the serialized sole writer:
   - actuator: `number.eva_charge_current` only
   - 0 A is pause/stop
   - triggers: target, enable, fused plug, unexpected measured draw, Tesla
     setpoint change, TeslaMate recovery, `/5` backstop
   - writes only with fused plug on and TeslaMate alive
   - writes on a zero crossing, setpoint delta of at least 2 A, unexpected draw
     at a 0 A target, or measured divergence above 2 A
   - removed wake/wait and every `switch.eva_charge` action
   - changed mode from `restart` to `single`
6. Deployed with the documented SSH stream plus `sudo tee`.
7. Ran the full live HA config check, then reloaded only `template` followed by
   `automation`.
8. Updated and published canonical/live handoff documents:
   - `/config/docs/START_HERE.md`
   - `/config/docs/brain_v4/CURRENT_STATE.md`
   - `/config/docs/brain_v4/OPERATING_RUNBOOK.md`
   - `/config/docs/brain_v4/ev-amperage-modulation-design.md`
9. Backed up those live docs with
   `.bak_pre_ev_0a_12a_cutover_20260723_1458` suffixes.

## Validation evidence

- Local YAML parse: all three changed functional files passed.
- `git diff --check`: clean for functional and documentation files.
- Live full config validation:
  - `result=valid`
  - `errors=null`
  - `warnings=null`
- Narrow reloads:
  - `template.reload`: success
  - `automation.reload`: success
- Post-reload live state:
  - `sensor.ev_shadow_target_amps=0`, branch `away`,
    `max_amps_safety_cap=12`
  - `sensor.ev_effective_charge_current=0`, reason `away`,
    `hard_max_amps=12`
  - automation on and idle
  - TeslaMate remains `0 A / 0 kW`
  - apply counter remains `621`; no away-car command occurred
- Live template scenario matrix:
  - target 0 / setpoint 16 / actual 15 -> write 0
  - target 12 / setpoint 16 / actual 15 -> write 12
  - target 12 / setpoint 12 / actual 12 -> no write
  - target 5 / setpoint 6 / actual 6 -> no write (1 A hysteresis)
  - target 0 / setpoint 0 / actual 15 -> re-issue 0
- Active writer audit:
  - one `number.set_value` target for `number.eva_charge_current`, in automation
    `1778531474733`
  - zero active `entity_id: switch.eva_charge` targets
- Promotion/isolation audit:
  - the only package outside `ev_modulation_shadow.yaml` referencing
    `sensor.ev_shadow_*` is the deliberate
    `ev_charge_guard.yaml -> sensor.ev_shadow_target_amps` promotion
  - other shadow diagnostics remain unconsumed by actuator packages
- Post-reload system-log sweep found no EV/template errors. Existing unrelated
  Watchman, Adaptive Lighting, Meross, Shelly, UniFi, and historical network
  warnings remain.
- SHA-256 parity was confirmed between local files and all three live functional
  files, and between canonical docs and all four live doc copies.

## Failed commands and recovery

- Initial backup attempt without `sudo` failed with permission denied and changed
  nothing. Repeated with the runbook's `sudo cp`; backup hashes matched sources.
- SCP/SFTP upload failed because the HA SSH add-on does not expose that
  subsystem; live hashes confirmed no change. Recovered with the documented
  byte stream to `sudo tee`, then verified SHA-256 parity.
- Mandatory `scripts/sync-ha-down.sh` transferred all files in this scope but
  returned rsync exit 23 for five known protected, unrelated files: one pinned
  entity-registry backup, three ESPHome device-builder private files, and
  `zigbee2mqtt/secret.yaml`. No workaround was attempted for those secrets.
  Recovery was verification, not mutation: all three functional files, all four
  canonical/live doc pairs, and this session log matched by SHA-256 after sync.

## Outcome

**PASS_WITH_NOTES**

E5/E6 are live, quiescent, and fail closed while the car is away. The control
path is amperage-only with defence-in-depth 12 A clamps. No positive-current
test was run because Eva was away and the existing circuit has already produced
PCS/BMS voltage-drop alerts.

## Next actions

1. On the first natural home plug-in, supervise the canary:
   - confirm fused plug and TeslaMate liveness
   - confirm the inactive 16 A Tesla request is clamped to the 0–12 A target
   - verify with TeslaMate actual current/power and Fox load/voltage
   - command/hold 0 A immediately if any PCS/BMS voltage alert recurs
2. Collect clean post-cutover days; exclude 2026-07-23 from performance scoring.
3. Do not raise the hard 12 A site ceiling until the new dedicated circuit is
   commissioned and its voltage behaviour is independently verified.
4. Repair Phase C only after Phase B validation and at least one clean
   post-cutover EV day.
