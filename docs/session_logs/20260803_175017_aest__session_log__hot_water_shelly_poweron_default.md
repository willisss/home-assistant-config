# Session Log — Hot-water Shelly power-on default set to OFF

**AI-WRITE-SYNC:** `banksia-quokka-tender-4417`

**Timestamp (AEST):** 2026-08-03 17:50:17
**Host/context:** HA box `ha` (192.168.1.9) via SSH addon; Shelly Plus 1PM at
192.168.1.47 (`shellyplus1pm-a0dd6c2a5b94`, "Garage : Hot water system : Switch")
**Previous marker observed:** `jasper-emu-mandrel-6187` (commit `d3da46f`, session log
`20260801_150000_aest__session_log__bridge_coverage_redesign_plan.md`)

## Scope

Rich asked whether `switch.garage_hotwatersystem`, currently `off`, could turn on
overnight and add load to a battery already short for the night (SoC 23%, usable
4.84 kWh, `BRIDGE_SHORT_BLOCKED_PRICE`, gap 5.21 kWh).

Investigation found the automation layer safe but the **device** unsafe: the Shelly's
relay power-on default was `initial_state: "on"`, so any reboot energises a ~3.4 kW
element before HA can intervene.

## Findings

### Automation layer — safe, no action taken

`Hot Water - control mains window` (id 1778708280163) re-evaluates on a `/10`
time_pattern. Today's windows are both in the past — primary 10:30–13:30, fallback
15:45–17:15 — and `input_boolean.hot_water_heated_today` is `on`, so every tick lands
in the `default:` branch and calls `switch.turn_off`. Window computation is bounded to
daytime by construction (primary_start floor 10:30, primary_end cap 15:30,
fallback_end hard-coded 17:15, peak fallback 12:30), so no overnight window can be
synthesised even if `sensor.solcast_pv_forecast_peak_time_today` drops out.

`Restart Hotwater` (id 1774857018458) is `weekday: [sun]` at 03:00. 2026-08-03 is a
Monday; next firing 2026-08-09.

Grep of `automations.yaml`, `scripts.yaml`, `scenes.yaml`, `packages/*.yaml`,
`configuration.yaml` for `switch.garage_hotwatersystem` returned 6 hits, all inside
the hot-water automations already reviewed. No other writer.

### Device layer — the actual hazard, now fixed

`Switch.GetConfig` reported `initial_state: "on"`. Observed live earlier the same day:

```
08:22:55  switch -> unavailable      (Shelly rebooted)
08:39:51  switch -> on               3258 W drawn
08:40:00  switch -> off              caught by the /10 tick
```

Exposure was 9 s only because the reboot landed 9 s before a tick. Worst case is a
reboot immediately after a tick: up to 10 min at ~3.4 kW ≈ 0.57 kWh — ~12% of tonight's
remaining usable capacity. Reboot triggers that exist: mains/wifi blips and
`Hot Water - restart Shelly when temp sensor drops out`
(`hot_water_temp_sensor_restart_shelly_on_fault`), which fired at 08:27 today.

## Actions performed

1. Baseline captured: `initial_state=on`, `output=false`, `apower=0.0`.
2. Applied via authenticated-free JSON-RPC POST to `http://192.168.1.47/rpc`:
   `Switch.SetConfig {"id":0,"config":{"initial_state":"off"}}`
   → `{"result":{"restart_required":false}}`.
3. Readback confirmed `initial_state=off`; relay untouched (`output=false`).
4. **Failure and recovery (recorded per protocol §"If any command fails"):** first
   reboot-verification attempt used `Sys.Reboot` over unauthenticated RPC and was
   refused with `403 unauthorized`. The device did not reboot — uptime advanced
   32841 → 32904 (+63 s across ~60 s of polling), continuous. The PASS printed by that
   first harness was therefore vacuous and was discarded. Note the asymmetry: on this
   device `Switch.SetConfig` succeeds unauthenticated while `Sys.Reboot` does not.
5. Re-ran the test through the authenticated path HA itself uses — `button.press` on
   `button.shellyplus1pm_a0dd6c2a5b94_restart`, the same button the fault automation
   presses.

## Validation evidence

Real reboot confirmed and relay stayed dark:

- device unreachable at t+2.5 s (`URLError`) — genuine reboot, not a config readback
- uptime reset 32928 → 79 s
- `output=False`, `apower=0.0 W` on every sample from t+5.0 s through t+70.0 s
- `initial_state=off` persisted across the reboot
- direct contrast: the 08:39 reboot today produced `on` / 3258 W at the same point

HA-side state after the reboot: `switch.garage_hotwatersystem=off`,
`sensor.garage_hotwatersystem_power=0.0`,
`sensor.garage_hotwatersystem_device_temperature=47.8`,
`binary_sensor.garage_hotwatersystem_overpowering=off`,
`input_text.hot_water_last_decision` unchanged (mains disabled outside windows).

Battery at close: SoC 22%, usable 4.64 kWh, load 0.643 kW, `Self Use`,
`BRIDGE_SHORT_BLOCKED_PRICE gap=5.18 buy=0.38 limit=0.2` — unchanged posture, the
evening peak arrived as forecast.

## Files touched

**Remote (box):** none. The only write was to Shelly device NVS config at
192.168.1.47 (`Switch.SetConfig`, key `initial_state`). No HA YAML, helper,
automation, dashboard or `.storage` change.
**Local (repo):** none.
**This log:** `/config/docs/session_logs/20260803_175017_aest__session_log__hot_water_shelly_poweron_default.md`

## Outcome

**PASS_WITH_NOTES** — fix applied and proven by a real reboot. The note is the failed
unauthenticated `Sys.Reboot` attempt in step 4, which produced a meaningless PASS
before the test was redone correctly.

## Next actions

- No commit made. This transaction changed no repository files, and the working tree
  already carries unrelated pre-existing modifications (`config/automations.yaml`,
  `config/packages/ev_charge_guard.yaml`, `config/packages/ev_modulation_shadow.yaml`,
  `config/zigbee2mqtt/configuration.yaml`, two ev-modulation design docs, plus two
  untracked July session logs). Committing here would violate the path-scoping rule in
  `AI_WRITE_SYNC_PROTOCOL.md`. This log reaches the repo on the next `sync-ha-down.sh`
  — check for repo-only files under `config/` before running it (`--delete` trap).
- Consider whether the other Shelly relays carry `initial_state: "on"`. Not audited
  this session; the same fail-open applies to anything switching a real load.
- Tonight: battery still short 5.18 kWh and blocked on price; first slot at/below the
  0.20 buy limit is ~23:00. Deferring heavy loads past then remains the useful lever.
