# Session Log — Garage departure automation: gate on Frigate car presence

1. **Timestamp (AEST):** see filename (20260725_154221)
2. **Host/context:** MacBook -> ssh `hassio@192.168.1.9` (sudo) + supervisor-proxy REST + recorder history API. Requested by Rich: "undesired behaviour when the car is parked on the driveway, then drives off, which causes the door to open."
3. **Scope:** `config/automations.yaml`, automation id `1784788800001` (`Garage - Open when Eva shifts into gear at home`). Live decision-path change (garage door open trigger).

## Diagnosis

The automation's only location gate is `device_tracker.eva_teslamate_location == home`, a 50m-radius zone check — it cannot distinguish "parked in the garage" from "parked in the driveway." This was a known accepted gap from the 18-19 Jul build (see memory `garage-auto-open`).

Pulled 7 days of history (`/core/api/history/period`) for `sensor.eva_teslamate_shift_state`, `cover.door_garage_roller_switch`, `binary_sensor.eva_teslamate_plugged_in`, `sensor.garage_car_detector_raw`, `binary_sensor.garage_car_present`. Correlated every door-open event with a preceding D/R shift within 10s to isolate the 9 automation-triggered opens since deploy, then checked the plug/Frigate state just before each:

| Trigger (UTC) | Plugged in beforehand | Frigate car in garage |
|---|---|---|
| 18 Jul 22:14 | yes | (detector not yet built) |
| 19 Jul 01:45, 01:49 | no | (detector not yet built) |
| 20 Jul 22:08 | no | no (0 for ~15h around it) |
| 21 Jul 05:39 | no | no (0 for ~1h around it) |
| 22 Jul 22:34 | no | no (0 for ~1.5h around it) |
| 24 Jul 07:11 | no | no (0 for ~1.5h around it) |
| 24 Jul 22:47 | no | no (0 for ~15h around it) |
| 25 Jul 04:40 | yes (unplugged 16s prior) | not checked — plug confirms genuine |

5 of 6 firings with Frigate coverage show no car detected in the garage in the hours around the open — consistent with driveway (or elsewhere-in-zone) departures triggering the door pointlessly. This is the reported bug, and it looks like the dominant case, not a rare edge.

Checked `sensor.garage_car_signal_compare` for stuck-false-zero risk: mostly `unavailable`/`count_unavailable` (the native Frigate MQTT count sensor has been down most of the observation window, so cross-validation is thin), but the 2 genuine `count_false_zero`/`count_false_positive` samples from 19 Jul both implicated the *native* MQTT sensor, not `garage_car_detector_raw` (the direct API poll used here). `binary_sensor.garage_car_present` fails to `unavailable`, not `off`, when its input is stale (confirmed in the 19 Jul build) — safe failure direction: worst case is a missed genuine auto-open, never a spurious one.

## What changed

Added a 4th condition to automation `1784788800001`:
```yaml
- condition: state
  entity_id: binary_sensor.garage_car_present
  state: 'on'
```
Updated the automation `description` to note the new gate and why. No other automations touched.

## Files touched

- Remote: `/config/automations.yaml` (backed up first to `/config/automations.yaml.bak_pre_garage_presence_gate_20260725_1539`)
- Local (post `sync-ha-down.sh`): `config/automations.yaml` — not yet committed (commit is Rich's call per repo convention: only commit on explicit request)

## Validation evidence

- Patched file parsed cleanly with an `!include`-tolerant YAML loader (86 automations total, unchanged count).
- `homeassistant/check_config` REST call returned cleanly; `docker logs` showed no config errors in the following window (only an unrelated pre-existing Deebot integration auth error).
- `automation/reload` called; entity `automation.garage_open_when_eva_shifts_into_gear_at_home` `last_changed` advanced to reload time, state stayed `on`.
- `GET /api/config/automation/config/1784788800001` confirms the live loaded config has exactly the 4 conditions including the new `binary_sensor.garage_car_present == on` gate.
- Post-deploy spot check: `binary_sensor.garage_car_present` currently reads `on` (`detector_raw: 1`) — car is actually home and detected, so the gate is not stuck closed and won't block tonight's genuine departure.

## Outcome

`PASS_WITH_NOTES`. Fix is live and verified loaded. Note: the presence detector has not yet been exercised through a Frigate restart with this automation depending on it — tomorrow (26 Jul) is the weekly Sunday 04:30 Frigate addon restart, the scenario most likely to expose a stuck/false reading. Failure direction is safe (blocks an auto-open, doesn't cause a spurious one) but worth watching.

## Next actions

- Observe behaviour through the 26 Jul 04:30 Frigate restart; confirm `binary_sensor.garage_car_present` recovers (goes `unavailable` briefly, not stuck `off`) and that a subsequent genuine departure still auto-opens.
- If a real departure is ever missed because the gate reads `off`/`unavailable` incorrectly, that's the signal the detector needs more hardening (e.g. the still-unresolved false-zero window from 19 Jul) before trusting it further.
- Repo commit for `config/automations.yaml` is prepared locally but intentionally left uncommitted — ask Rich before committing.
