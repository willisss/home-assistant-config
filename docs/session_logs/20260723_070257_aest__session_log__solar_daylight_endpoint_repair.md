# Session log — solar shadow daylight endpoint repair

**Date:** 2026-07-23 07:02 AEST
**Scope:** repair the observation-only solar-sufficiency shadow's first daylight
execution. No Brain4 decision, inverter, EV, helper, `.storage`, or cutover change.

## Authorization and baseline

Rich explicitly requested the daylight parsing defect be fixed after the foggy-
morning assessment exposed it. The live host was synced and checked first.

- `input_boolean.brain4_controller_armed`: `on`
- `input_boolean.brain4_shadow_mode`: `off`
- `input_select.brain4_manual_override`: `Auto`
- `select.fox_work_mode`: `Self Use`
- `sensor.brain4_data_fresh`: `True`
- live and local target hashes matched before editing

The repository already contained unrelated runtime/backup debris, including the
changing Zigbee coordinator backup and prior `.bak_pre_*` mirrors. These were
preserved and excluded from the scoped commit.

## Root cause

The first direct post-sunrise run of
`/config/scripts/brain4_solar_sufficiency_shadow.py` returned:

```text
TypeError: fromisoformat: argument must be str
```

The HA API exposed `sun.sun.attributes.next_setting`, but Recorder's newest
`sun.sun` row retained only `{"friendly_name":"Sun"}`. The SELECT-only engine
therefore saw `state: above_horizon` with a missing `next_setting` and passed
`None` to `datetime.fromisoformat`. The command-line entity kept displaying its
last successful pre-dawn result, making `0% / not_needed` stale after sunrise.

This did not affect live Brain4: the shadow has no consumer or service path.

## Repair

Changed:

- `/config/scripts/brain4_solar_sufficiency_shadow.py`
- `/config/packages/brain4_solar_sufficiency_shadow.yaml`
- repo test
  `docs/brain_v4/Ground-Up-Model/tests/test_brain4_solar_sufficiency_shadow.py`

The new endpoint resolver:

1. returns the current time while the sun is below the horizon;
2. prefers a valid future Recorder `next_setting` when present;
3. otherwise uses the end of today's final positive Solcast half-hour slot; and
4. fails explicitly if the sun is above the horizon but neither source exists.

The output now publishes `daylight_end_at` and `daylight_end_source`. The Solcast
fallback preserves the engine's no-HA-token and Recorder-SELECT-only isolation
contract.

Backups:

- `/config/scripts/brain4_solar_sufficiency_shadow.py.bak_pre_daylight_endpoint_20260723_070053`
- `/config/packages/brain4_solar_sufficiency_shadow.yaml.bak_pre_daylight_endpoint_20260723_070053`

## Validation and live evidence

- Python compile: pass
- YAML parse: pass
- `git diff --check`: pass
- solar/statistical/scorecard regression suite: 21/21 pass
- new tests cover missing-attribute fallback and valid `next_setting` preference
- pre-deployment live dry-run: `error: null`
- Home Assistant config check: `valid`, no errors/warnings
- narrow reload: `command_line.reload` only; no restart
- deployed script/package hashes matched local source
- shadow consumer and actuator greps: clean
- relevant recent HA log sweep: clean

The repaired 07:01 AEST live entity reported:

- `daylight: true`
- `daylight_end_at: 2026-07-23T17:30:00+10:00`
- `daylight_end_source: solcast_last_positive_slot`
- current forecast/archive ages and `error: null`
- shortfall probability 63.4%, insurance recommendation capped at 15.0 kWh,
  action `outside_midday_window`, under fog and the current load distributions

That risk output is observation only and triggered no command. Final control
posture remained armed / not-shadow / Auto / Self Use with data fresh.

## Documentation

Updated canonical and live copies of:

- `docs/START_HERE.md`
- `docs/brain_v4/CURRENT_STATE.md`
- `docs/brain_v4/OPERATING_RUNBOOK.md`
- `docs/brain_v4/solar-sufficiency-shadow-design.md`

The existing live documents were backed up with suffix
`.bak_pre_daylight_endpoint_20260723_070239`.

## Rollback

Restore the two `.bak_pre_daylight_endpoint_20260723_070053` config files,
validate, and reload `command_line`. For a later rollback prefer reverting the
git commit so intervening edits are preserved. No database or `.storage` rollback
is required.
