# Session log — Brain4 solar sufficiency / midday insurance shadow

**Date:** 2026-07-22 AEST
**Scope:** additive analytical shadow, permanent Solcast curve archive, tests and
canonical documentation. No cutover or actuator change.

## Authorization and safety boundary

Rich explicitly requested the shadow be built, documented, and described for
future Brain iterations. Shadows remain isolated; no authority was given to
change live Brain4, EV charging, inverter mode, or `.storage`.

The new model has no HA token/service path and executes SELECT-only SQL. The
archive writer can create and `INSERT IGNORE` only into its own table,
`brain4_solar_forecast_archive`. The package contains no inverter, EV, helper,
or Brain4 action.

## Baseline

Before deployment the repo was clean and the three live target files were
absent. Live posture was checked first:

- `input_boolean.brain4_controller_armed`: `on`
- `input_boolean.brain4_shadow_mode`: `off`
- `sensor.brain4_data_fresh`: `True` (operational inputs fresh; Solcast-today
  slow-source flag was stale after sunset)
- `input_select.brain4_manual_override`: `Auto`
- `select.fox_work_mode`: `Self Use`
- `sensor.brain4_ledger`: available; `sensor.brain4_ledger_age`: 2.0 min at
  final posture verification
- `sensor.ev_shadow_target_amps`: 0 A, branch `unplugged`

## Files added

- `/config/packages/brain4_solar_sufficiency_shadow.yaml`
- `/config/scripts/brain4_solar_sufficiency_shadow.py`
- `/config/scripts/brain4_solar_forecast_archive.py`
- repo test:
  `docs/brain_v4/Ground-Up-Model/tests/test_brain4_solar_sufficiency_shadow.py`
- canonical design:
  `docs/brain_v4/solar-sufficiency-shadow-design.md`

The package publishes:

- `sensor.brain4_solar_sufficiency_shadow`
- `sensor.brain4_midday_insurance_shadow`
- `automation.brain4_shadow_archive_solcast_curve_30_min`
- `shell_command.brain4_solar_forecast_archive`

## Files documented

- `README.md` (repo only)
- `/config/docs/START_HERE.md`
- `/config/docs/brain_v4/CURRENT_STATE.md`
- `/config/docs/brain_v4/OPERATING_RUNBOOK.md`
- `/config/docs/brain_v4/HELPER_INVENTORY.md`
- `/config/docs/brain_v4/statistical-shadow-design.md`
- `/config/docs/brain_v4/solar-sufficiency-shadow-design.md` (new)

The five pre-existing live documents were backed up beside their targets with
suffix `.bak_pre_solar_sufficiency_shadow_20260722_205843`. All canonical
repo/live doc hashes matched after publication.

## Model and archive evidence

Recorder does not retain Solcast's large `detailedForecast` attribute, despite
the API exposing it. Both scripts therefore read the integration cache at
`/config/solcast_solar/solcast.json`; the analytical engine still reads all HA
history/state through SELECT-only MariaDB queries.

The initial archive seed inserted 96 half-hour rows (48 today + 48 tomorrow).
Verification caught two bootstrap issues before completion:

1. one snapshot was being treated as a downward forecast revision; fixed so
   revision weighting is neutral until two distinct snapshots exist and an
   older comparable baseline is at least 90 minutes behind;
2. UTC slot dates initially split two Brisbane forecast days across three SQL
   dates. The 96 rows were first copied to
   `brain4_solar_forecast_archive_bak_pre_local_date_20260722`; then only 40
   incorrect `target_date` values were normalised to UTC+10. Final health was
   96 rows / 1 snapshot / 2 target days. Normal operation remains append-only.

The installed 21:04 AEST model result was:

- `error: null`, confidence `medium`
- actual/prior-day-forecast calibration days: 29 (28.2 effective)
- historical capture P10/P50/P90: 0.534 / 0.692 / 0.815
- actual solar today: 12.4 kWh vs elapsed P50 forecast 20.063 kWh
- night-load P10/P50/P90: 4.765 / 5.623 / 8.933 kWh
- battery: 17.424 kWh / 43.6%
- conservative dawn margin: 2.991 kWh
- shortfall probability: 0.0%
- recommended insurance: 0.0 kWh; action `not_needed`
- archive revision: `null`, factor 1.0, one snapshot

## Validation and reload

- Python compile: pass
- YAML parse: pass
- `git diff --check`: pass
- combined statistical + solar shadow unit suite: 15/15 pass
- Home Assistant config check: `valid`, no errors/warnings
- narrow reloads: `shell_command.reload`, `command_line.reload`,
  `template.reload`, `automation.reload` all HTTP 200; no restart
- final presentation refresh: command-line/template sensors available, no
  `unknown`/`unavailable`
- scheduled archive tick fired at 21:00 AEST; automation remains `on`
- recent HA log sweep: no matching new errors
- live and repo isolation greps: no consumer outside the new package
- actuator sweep: only the isolation comment names `select.fox_work_mode` /
  `number.eva_charge_current`; no action/service call

Final file hashes for all three installed config targets and all six published
docs matched the local source.

## Future-use boundary

The new design requires at least 30 distinct archive target days, calibrated
coverage/probability scoring, Recorder counterfactual replay, persistence and
hysteresis, bounded energy/target-SoC control, fail-closed behavior, no sell/EV
coupling, and explicit cutover approval. Until then both sensors remain
presentation-only.

## Rollback

The three config targets were new. The first installed sufficiency script is
backed up as
`brain4_solar_sufficiency_shadow.py.bak_pre_revision_bootstrap_20260722_2057`;
the original archiver is backed up as
`brain4_solar_forecast_archive.py.bak_pre_local_date_20260722_205843`.

To disable, remove/restore the package/scripts, validate, and reload
`shell_command`, `command_line`, `template`, and `automation`. Do not delete the
custom archive as part of ordinary rollback; it is isolated analytical history.
