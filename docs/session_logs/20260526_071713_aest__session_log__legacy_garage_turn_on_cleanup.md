# Remote Session Log

- Timestamp (AEST): 2026-05-26 07:17:13
- Host: 192.168.1.9
- Origin: VM (Windows 11 / VS Pro)
- Scope: cleanup (remove legacy garage-light startup/restart turn-on path)

## Problem Statement

User reported the garage lights coming on at Home Assistant startup / restart.
Required: remove the legacy behaviour that turns the garage lights on during
restart, while preserving the new shadow presence model already deployed
(`ha/presence_model.yaml`).

## Root Cause

Two legacy automations in `/config/automations.yaml` had state triggers with
no `from:` clause:

1. `Turn On Garage and Laundry Light` (id `1723194598635`) - triggered on
   `binary_sensor.sensor_door_laundry_contact` and
   `cover.door_garage_roller_switch` with bare `to: 'on'` / `to: open` (and
   the inverse). Action: `switch.turn_on` ->
   `switch.garage_ceilinglight`, `switch.garage_benchlight`.
2. `Garage Ceiling Lights - turn on` (id `1774164970588`) - triggered on
   `cover.door_garage_roller_switch` (`to: open`),
   `binary_sensor.garage_all_occupancy` (`to: 'on'`),
   `binary_sensor.sensor_door_laundry_contact` (`to: 'on'`). Action:
   `switch.turn_on` -> `switch.garage_ceilinglight`.

When HA restarts, entities restore from `unknown` / `unavailable` to their
real state. HA treats those transitions as real state changes, so triggers
without an explicit `from:` fire and the garage lights turn on.

## Actions

- Backed up `/config/automations.yaml` ->
  `/config/automations.yaml.bak.20260526_070135` (sudo cp).
- Patched both automations in place with a Python heredoc (idempotent string
  match), adding explicit `from:` to every state trigger:
  - Automation `1723194598635`: laundry contact gets `from: 'off' -> 'on'`
	and `from: 'on' -> 'off'`; roller door gets `from: closed -> open` and
	`from: open -> closed`.
  - Automation `1774164970588`: roller door gets `from: closed -> open`;
	occupancy gets `from: 'off' -> 'on'`; laundry contact gets
	`from: 'off' -> 'on'`.
- Adjusted description text: `Explicit from-state prevents restart
  restoration ...` (replacing the original literal `from:` which broke
  YAML parsing the first time around).
- `sudo docker exec homeassistant python -m homeassistant --script
  check_config -c /config` returned exit 0.
- Restarted HA core (`sudo docker restart homeassistant`) and waited 30 s
  for warm-up. Restart healthy.
- Pulled the patched file back to the workspace mirror at
  `ha/automations.yaml` via ssh + base64 (scp not available).

## Investigation Beyond The Two Automations

Performed a wider sweep to make sure no other startup-triggered path turns
the garage switches on:

- Searched `/config/automations.yaml` and `/config/packages/` for
  `homeassistant_started`, `platform: homeassistant`, `trigger:
  homeassistant`, `startup`, and references to `switch.garage_ceilinglight`
  / `switch.garage_benchlight`. Only Brain4 startup hooks were found, none
  of which touch the garage switches.
- Counted occurrences of `garage_ceilinglight` / `garage_benchlight` in
  `/addon_configs/a0d7b954_nodered/flows.json` -> 0.
- Inspected both Shelly Plus 1PM units via local RPC:
  - `192.168.1.48` (ceiling): `in_mode: follow`, `initial_state: off`,
	`auto_on: false`, no scripts, no webhooks, one harmless weekly OTA
	schedule (`Shelly.Update`). Live `source: WS_in` -> last command came
	from the physical input (wall paddle).
  - `192.168.1.46` (bench): `in_mode: detached`, `initial_state:
	restore_last`, no scripts, no schedules, no webhooks. Live `source:
	WS_in`.
- MariaDB state history for `switch.garage_ceilinglight` over the last 36
  hours shows context_id / context_parent_id are `NULL` for the post-restart
  `on` rows. That is HA observing the device's actual state at startup
  rather than HA commanding it; combined with the Shelly `source: WS_in`
  evidence, the lights are currently on because the wall paddle was used,
  not because any automation fired.

## Validation Evidence

| Check | Result |
|---|---|
| `check_config` | exit 0 |
| HA restart | successful, no related errors |
| `automations.yaml` lines 1-30 | patched `Turn On Garage and Laundry Light` |
| `automations.yaml` lines 2465-2495 | patched `Garage Ceiling Lights - turn on` |
| Shelly ceiling `Schedule.List` | only weekly `Shelly.Update`, no relay control |
| Shelly ceiling `Script.List` | empty |
| Shelly ceiling `Webhook.List` | empty |
| Shelly bench `Schedule.List` / `Script.List` / `Webhook.List` | all empty |
| Presence model shadow package | untouched, still gated (`presence_model_active: off`) |
| Lighting dashboard | untouched |

- `ha/automations.yaml` sha256 (post-patch, local mirror):
  `3226248d87c488666538da88e95d420d3408cf3e3d986378692b1730dde5c804`.
- Same sha256 confirmed on host at `/config/automations.yaml`.

## Files Touched

- Remote
  - `/config/automations.yaml` (patched: explicit `from:` on triggers in
	two automations)
  - `/config/automations.yaml.bak.20260526_070135` (backup, new)
  - `/config/docs/session_logs/20260526_071713_aest__session_log__legacy_garage_turn_on_cleanup.md`
	(new, will be mirror of this file)
- Local
  - `ha/automations.yaml` (new mirror of patched live file)
  - `docs/session_logs/_mirror_from_ha/20260526_071713_aest__session_log__legacy_garage_turn_on_cleanup.md`
	(this log)
  - `docs/lighting/PRESENCE_MODEL.md` (appendix: legacy-cleanup note)

## Outcome

- Status: PASS
- Legacy startup/restart turn-on path is neutralised: restart restoration
  no longer satisfies any garage turn-on trigger.
- Shadow presence model untouched and still gated off.
- The Shelly ceiling unit is still `in_mode: follow`, so the physical wall
  paddle continues to drive the relay. This is intentional for now; flip to
  `detached` later when the presence model takes write authority.

## Next Actions

- Continue 48 h shadow soak of the presence model.
- When ready to cut over, change Shelly ceiling `in_mode` to `detached`
  (RPC: `Switch.SetConfig` with `{id:0, config:{in_mode:"detached"}}`) and
  enable `input_boolean.presence_model_active`.
- Once the presence model is authoritative, delete (not just disable) the
  two legacy automations.
