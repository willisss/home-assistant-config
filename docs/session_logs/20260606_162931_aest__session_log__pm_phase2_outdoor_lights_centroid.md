# Session Log: PM Phase 2 + Outdoor Lights Standardisation + Centroid Shadow

- Timestamp: 2026-06-06 16:29:31 AEST
- Host/context: Windows main profile (`QICNT\richardwil`), HA core 2026.6.1, endpoint `https://192.168.1.9:8123`
- Scope: Presence Model Phase 2 delivery, outdoor lights audit + standardisation
  (Option A for laundry door light), and a new Frigate centroid/direction
  shadow package for path-aware future logic.
- Outcome: **PASS**

## Actions Performed

### 1. Presence Model - Phase 2 delivered (mirrors armed, master gated)

- Verified mirror gate logic in `config/packages/presence_model.yaml` is
  `state input_boolean.presence_model_active == on` as the first step inside
  each mirror's action chain.
- Turned both mirror automations on:
  - `automation.pm_mirror_garage_gated` -> `on` (last_changed 2026-06-06 05:17:14)
  - `automation.pm_mirror_deck_gated` -> `on` (last_changed 2026-06-06 05:17:14)
- Master gate left off: `input_boolean.presence_model_active = off`,
  `input_boolean.garage_lights_hold = off`, `input_boolean.deck_lights_hold = off`.
- Counters continue to record would-fire events for shadow review.

### 2. Outdoor lights audit (excluding mower / Tesla)

- Walked all 5 outdoor Shelly people-focused lights and their automations
  (front door, deck, Cornford gate, Cornford side / front driveway, laundry door).
- Confirmed that the existing laundry behavior was driven only by the laundry
  door contact (on/off both fired, dark gate, 5 min auto-off, mode single).
- Pulled history for the past several laundry-door events to test whether the
  deck/laundry approach corridor presence sensors (Frigate critical-zone
  occupancy on `deck_cam` and `deck_stairs_cam`) actually predict the door
  open. Result: 4 of 4 events covered, with deck_cam typically firing
  7-8 seconds before deck_stairs_cam on the standard path:
  back door -> deck cam -> stairs cam -> laundry door.

### 3. Option A locked in for laundry door light

Goal: 2 minutes auto-off since last presence detection, with the most
relevant sensor for that light. For the laundry door, the relevant sensor is
the OR of the two deck-corridor entry-critical Frigate sensors.

- Added to `config/templates.yaml` (live `/homeassistant/templates.yaml`):

  ```yaml
  - binary_sensor:
      - name: "Laundry Door Light Presence"
        unique_id: laundry_door_light_presence
        device_class: occupancy
        delay_off:
          minutes: 2
        state: >
          {{ is_state('binary_sensor.deck_entry_critical_person_occupancy','on')
             or is_state('binary_sensor.deck_stairs_entry_critical_person_occupancy','on') }}
  ```

- Rewrote two automations in `config/automations.yaml` (kept their ids):
  - `1774163212764` -> alias "Laundry Door Light - Turn on (Option A presence)"
    triggers: presence sensor off->on; door contact off->on (safety kick);
    condition: sun below_horizon; action: switch.turn_on; mode: restart.
  - `1774163425566` -> alias "Laundry door light - auto turn off (Option A)"
    triggers: presence sensor on->off; switch on for 5 min watchdog;
    action: switch.turn_off; mode: restart.
- Live verification:
  - `binary_sensor.laundry_door_light_presence` state `unknown` until
    first deck-corridor person event (occupancy device_class, friendly name
    "Laundry Door Light Presence") -- entity loaded.
  - `automation.laundry_door` (id `1774163212764`) -> on, mode `restart`,
    alias updated.
  - `automation.laundry_door_light_auto_turn_off` (id `1774163425566`) -> on,
    mode `restart`, alias updated.

### 4. Centroid / direction shadow package

- Authored `config/packages/centroid_direction_shadow.yaml` (~410 lines).
  Listens to `frigate/events` MQTT and computes per-camera centroid `(cx, cy)`
  from `after.box`, delta `(dx, dy)` from the previous frame via
  `this.attributes`, and classifies direction (stationary / east / west /
  north / south) per event. No actuation. Purpose: build queryable
  trajectory history so later logic (e.g. "person leaving back deck") has a
  shadow source we can refer back to after a few days.
- Wrapped in package convention (top-level key `centroid_direction_shadow:`
  with `template:` nested under it) so that `!include_dir_merge_named packages`
  merges cleanly. Without this wrapper, HA rejected the file with
  `Setup of package 'template' failed: Invalid package definition
  'template': expected a dictionary`.
- Sensors created (all loaded, state `unknown` until first event):
  - `sensor.frigate_direction_deck_cam`
  - `sensor.frigate_direction_deck_stairs_cam`
  - `sensor.frigate_direction_frontdoor`
  - `sensor.frigate_direction_cornford_gate`
  - `sensor.frigate_direction_cornford_side`
  - `sensor.frigate_direction_front_driveway`

## Files Touched

Local (workspace):
- `config/packages/centroid_direction_shadow.yaml` (new, wrapped under
  package key)
- `config/templates.yaml` (appended Laundry Door Light Presence)
- `config/automations.yaml` (rewrote ids 1774163212764, 1774163425566)
- `docs/presence-model-productionisation.md` (added Phase 2 delivered status)
- `docs/session_logs/20260606_162931_aest__session_log__pm_phase2_outdoor_lights_centroid.md`
  (this file)
- `scripts/_validate_centroid.py` (helper used over ssh stdin to yaml.safe_load
  the package and enumerate sensors)

Remote (HA host):
- `/homeassistant/packages/centroid_direction_shadow.yaml`
  (md5 `483900d9f6369d36ea86819bdea1c936`, 410 lines, 23046 bytes)
- `/homeassistant/templates.yaml`
  (md5 `4881b728f06ed6440fe32fb009ad63e3`, 757 lines, 32469 bytes;
  backup at `/homeassistant/templates.yaml.bak_pre_optionA_<ts>`)
- `/homeassistant/automations.yaml`
  (md5 `d090b80ee2fa975ad72ed0785e3a05d9`, 4087 lines, 132476 bytes;
  backup at `/homeassistant/automations.yaml.bak_pre_optionA_<ts>`)

## Validation Evidence

- `POST /api/config/core/check_config` returned `{"result":"valid","errors":null,"warnings":null}`
  after each push.
- `POST /api/services/homeassistant/reload_all` -> 200; the 6
  `sensor.frigate_direction_*` entities then appeared in
  `GET /api/states`.
- `POST /api/services/template/reload` -> 200; subsequent
  `GET /api/states/binary_sensor.laundry_door_light_presence` returned the
  new sensor with `state=unknown` (no person in zone at the time).
- `POST /api/services/automation/reload` -> 200; both laundry automation
  states/aliases re-read from API confirm the rewrites are loaded.

## Issues / Notes

- `/api/error_log` returned 404 for the token; for now, parse errors are
  surfaced via `/api/config/core/check_config` which is reliable enough.
- The first attempt at the centroid package failed to load because it had
  `template:` at the top level. Under `!include_dir_merge_named packages`,
  every file must be a single-key dictionary where that key is the package
  name; integrations live underneath it. Recorded in repo memory.
- Workspace files default to CRLF; the HA host's ssh pipe corrupts CRLF
  (zsh interprets CR bytes), so pushes use an LF-normalised stream:
  `[IO.File]::WriteAllText(path, content.Replace("`r`n","`n"), UTF8 (no BOM))`
  before `Get-Content -Raw | ssh ha 'sudo tee ...'`.
- `scp`/`sftp` on the HA SSH addon returns `subsystem request failed on
  channel 0`; base64 / direct stream over `ssh ha 'cat > ...'` is the
  reliable push method.

## Next Actions

- Let the centroid shadow sensors accumulate history for several days, then
  decide whether a direction-aware variant of Option A is worth doing for
  the other outdoor lights (front door, Cornford gate, Cornford side).
- Watch the Option A laundry behavior over an evening + morning cycle and
  log any pathological patterns (light never turning on; presence sensor
  thrashing). The 5 min switch-on watchdog should be the only thing that
  ever rescues us from a stuck-on light.
- Continue PM Phase 2 soak (mirrors armed, master off) for the planned
  24 hours before scheduling Phase 3 cutover.

