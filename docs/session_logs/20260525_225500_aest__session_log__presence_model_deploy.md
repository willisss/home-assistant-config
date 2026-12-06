# Remote Session Log

- Timestamp (AEST): 2026-05-25 22:55:00
- Host: 192.168.1.9
- Origin: VM (Windows 11 / VS Pro)
- Scope: deploy (presence model package + shadow logic + dashboard refresh)

## Actions

- Pushed new package `/config/packages/presence_model.yaml` (sha256
  `0d87be85660cbbf9fad8e3bc69f9997f936bee30b3b7cb152e023c11cce90720`).
  Contents: 4 input_booleans, 5 input_numbers, 2 counters, 8 template
  binary_sensors, 5 template sensors, 4 automations (2 shadow loggers + 2
  gated mirrors). Wrapped under top-level `presence_model:` key per HA
  package convention.
- Fix #1: existing config used tabs in YAML on first push -> rewrote with
  pure 2-space indenting.
- Fix #2: first push was a flat dict-of-domains -> wrapped under
  `presence_model:` package key.
- Fix #3: discovered live entity is `switch.garage_ceilinglight` (no
  underscore between `ceiling` and `light`) -> updated 4 references in the
  package.
- Pushed dashboard rewrite to `/config/.storage/lovelace.dashboard_lighting`
  (sha256 `7966bcd923e2035f380de915b56d6103da20002d456d02fb648edc753fe02102`)
  with backup
  `lovelace.dashboard_lighting.bak_pre_presence_model_<timestamp>`.
- Dashboard changes:
  - New `Presence Model (shadow)` section at top of Lighting view: master
	toggle, last-decision summary, two would-change counters, soak-status
	markdown.
  - `Garage + Laundry` section: replaced opaque markdown with proposed-state
	tile, countdown tile, fused presence tile, traced-out tile, hold tile,
	and a real-time status markdown.
  - `Outdoors` section: deck-light row extended with proposed-state tile,
	countdown tile, cost/hour tile, hold tile.
- HA `check_config` returned exit 0, no errors / no warnings.
- HA core restarted; entities live and producing values.

## Validation Evidence (live values within 10 minutes of restart)

| Entity | State |
|---|---|
| `sensor.pm_garage_proposed_state` | `ON` (garage presence detected) |
| `sensor.pm_deck_proposed_state` | `OFF_QUIET` |
| `sensor.pm_garage_countdown` | `8.0` min |
| `sensor.pm_deck_countdown` | `0` min |
| `sensor.pm_last_decision` | `garage=ON \| deck=OFF_QUIET \| active=off` |
| `binary_sensor.pm_presence_garage` | `on` |
| `binary_sensor.pm_presence_laundry` | `off` |
| `binary_sensor.pm_presence_deck` | `off` |
| `binary_sensor.pm_traced_out_of_garage` | `off` |
| `counter.presence_model_garage_would_change` | `20` (incremented during shadow) |
| `counter.presence_model_deck_would_change` | `3` |
| `input_boolean.presence_model_active` | `off` (safe -- legacy automations still authoritative) |

- All 4 PM automations registered (`automation.pm_shadow_log_garage_proposed_change`,
  `automation.pm_shadow_log_deck_proposed_change`,
  `automation.pm_mirror_garage_gated`, `automation.pm_mirror_deck_gated`).
- Mirror automations are loaded with `initial_state: false`; they will not
  fire even if `presence_model_active` is flipped on by mistake.
- Local mirror of this log:
  `docs/session_logs/_mirror_from_ha/20260525_225500_aest__session_log__presence_model_deploy.md`.
- New operator doc: `docs/lighting/PRESENCE_MODEL.md`.

## Files Touched

- Remote
  - `/config/packages/presence_model.yaml` (new)
  - `/config/.storage/lovelace.dashboard_lighting` (rewrite; backup taken)
  - `/config/docs/session_logs/20260525_225500_aest__session_log__presence_model_deploy.md` (new)
- Local
  - `ha/presence_model.yaml` (new)
  - `ha/storage/lovelace.dashboard_lighting.json` (rewrite)
  - `docs/lighting/PRESENCE_MODEL.md` (new)
  - `docs/session_logs/_mirror_from_ha/20260525_213500_aest__session_log__presence_model_plan.md` (pre-deploy)
  - `docs/session_logs/_mirror_from_ha/20260525_225500_aest__session_log__presence_model_deploy.md` (this log)

## Outcome

- Status: PASS
- Notes: All shadow infrastructure live and emitting. No live light
  controlled. 48 h soak begins now. Master cutover boolean is **off**.
  Mirror automations are **disabled**.

## Next Actions (NOT for tonight)

1. Wait 48 h.
2. Run MariaDB queries to compare proposed-state transitions to actual
   switch.garage_ceilinglight / switch.deck_lights transitions.
3. Look for any `FORCE_OFF_CAP` events that fired against legitimate human
   presence (would mean cap is too tight).
4. If clean: disable legacy garage automations, enable `pm_mirror_*`, flip
   master to on, write cutover session log.

## End of Night

Calling it a night here per user request -- pre-deploy snapshot + deploy +
post-deploy log + operator doc all in place.
