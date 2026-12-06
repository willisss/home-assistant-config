# Session log — Brain4 statistical shadows

**Date:** 2026-07-21 15:47 AEST
**Scope:** Add isolated load-distribution and price-likelihood observation
shadows; update canonical handoff, current-state, runbook, inventory and design
references.
**Actuation:** None. No inverter, EV, helper, automation, or decision service was
called or changed.

## Baseline

- `input_boolean.brain4_controller_armed`: `on`
- `input_boolean.brain4_shadow_mode`: `off`
- `input_select.brain4_manual_override`: `Auto`
- `select.fox_work_mode`: `Self Use`
- `sensor.brain4_data_fresh`: `True`
- `sensor.brain4_ledger`: 9 tranches; age 0.5 min at baseline
- `sensor.ev_shadow_target_amps`: 0 A, `unplugged` at baseline
- All three new target files were absent on the live host.
- Existing unrelated repo changes in `config/automations.yaml`,
  `config/packages/presence_model.yaml`, and the garage-camera session log were
  preserved and excluded from this change.

## Live backups

Before documentation writes, these files were copied alongside their originals
with suffix `.bak_20260721_pre_statistical_shadows`:

- `/config/docs/START_HERE.md`
- `/config/docs/brain_v4/CURRENT_STATE.md`
- `/config/docs/brain_v4/OPERATING_RUNBOOK.md`
- `/config/docs/brain_v4/HELPER_INVENTORY.md`

The package, two engines and design doc were new files, confirmed absent before
deployment.

## Files added

- `/config/packages/brain4_statistical_shadows.yaml`
- `/config/scripts/brain4_load_distribution.py`
- `/config/scripts/brain4_price_likelihood.py`
- `/config/docs/brain_v4/statistical-shadow-design.md`
- `docs/brain_v4/Ground-Up-Model/tests/test_brain4_statistical_shadows.py`
  (repo-side test)

## Model boundary

- The load model uses `sensor.fox_load_power` LTS, real chronological windows,
  recency/season/day-type weights and a light BOM match. It explicitly labels
  its scope `whole-site-including-ev`; no untrustworthy Fleet charger-power
  subtraction was made.
- The price model uses actual Amber LTS plus the permanent forecast archive,
  calibration residuals by horizon, and the live dynamic profitable-sell bar.
  Local weather is not weighted a second time because Amber already incorporates
  market/weather expectations.
- The package contains only two `command_line` sensors and one presentation
  template. It has no automation, action, shell command, or service call.

## Validation before activation

- Pure regression tests: 8/8 passed, including the cross-midnight calendar-date
  regression and young-archive weighting.
- Broader Ground-Up suite: all runnable tests passed; discovery retained one
  pre-existing collection error because optional `pymysql` is not installed in
  the local system Python.
- Both engines were run from stdin against live Recorder before installation.
- Home Assistant `POST /api/config/core/check_config` returned
  `{"result":"valid","errors":null,"warnings":null}`.
- Installed engines returned valid JSON with `error: null`.
- Static mutation/service sweep of both engines was clean.
- Isolation grep found no references to the three new entities outside their
  package.
- `/config/automations.yaml` still has zero `fox_work_mode` references.

## Activation

Used the narrowest domains only:

1. `command_line.reload`
2. `template.reload`

No core restart was required.

## Live result

- `sensor.brain4_load_distribution_shadow`: 18.497 kWh (P90), P50 10.043,
  P10 8.471; 204 sample days / 81.0 effective / 30 weather-matched;
  confidence `medium`.
- `sensor.brain4_price_likelihood_shadow`: 12.1% probability of clearing the
  current 15.34c profitable-sell threshold; 86.9% probability of a <=10c buy
  slot; 234 sample days / 100.5 effective / 4 calibration days; confidence
  `building`.
- `sensor.brain4_statistical_outlook_shadow`: `building`, attributes include
  `shadow_only: True` and `feeds_brain4_decisions: False`.
- Post-activation Brain4 posture was unchanged: armed, live, Auto, Self Use,
  data fresh. Ledger age 2.0 min. EV modulation remained 0 A shadow (`away`).
- Relevant Home Assistant log sweep returned no errors.

## Documentation

Updated live and canonical references:

- `docs/START_HERE.md`
- `docs/brain_v4/CURRENT_STATE.md`
- `docs/brain_v4/OPERATING_RUNBOOK.md`
- `docs/brain_v4/HELPER_INVENTORY.md`
- `docs/brain_v4/statistical-shadow-design.md`
- repo `README.md`

## Rollback

Remove the new package and two new engine files, restore the four documentation
backups above, validate config, then reload `command_line` and `template`. No
runtime state or actuator setting needs reversal because the shadows created no
mutable state and issued no commands.
