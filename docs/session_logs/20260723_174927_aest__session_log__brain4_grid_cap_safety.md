# Session log — Brain4 grid-cap apply safety

- Timestamp: 2026-07-23 17:49:27 AEST
- Scope: approved plan Step 1 only
- Functional target: `/config/packages/brain4_apply.yaml`
- Live backup:
  `/config/packages/brain4_apply.yaml.bak_pre_grid_cap_safety_20260723_173934`
- Result: deployed, config-valid, reloaded and restored to `Auto`

## Baseline and source-of-truth checks

- Live/local SHA-256 before editing matched:
  `54857880935f2cdd62ffd6a18735f4f841027f7dd4745d6f36e058e3a80610be`.
- The normal sync-down transferred current files but exited 23 on known
  permission-protected secret/device files. Direct hashes confirmed parity for
  `brain4_apply.yaml`, `automations.yaml`, and all three handoff documents.
- Active writer grep found only `brain4_apply.yaml`; the twin `ev_protect` grep
  returned 2.
- Baseline posture: armed `on`, shadow `off`, data fresh `True`, manual `Auto`,
  requested/live mode `Self Use`.
- The Tesla was drawing 12 A / 3 kW while the battery supplied about 3.7 kW and
  grid import was near zero.

## Pre-deploy evidence

- Recorder samples from 17:29–17:35 AEST showed the corrected battery-aware cap
  between about 5.16 and 5.36 kW; the previous calculation returned 9.9 kW for
  every sampled row.
- Home Assistant scenario render passed:
  - live evening: requested `Force Charge`, applied `Force Charge`, cap ~5.2 kW;
  - insufficient headroom: entry refused, applied `Self Use`;
  - stale mid-charge: applied `Self Use`, mode return required;
  - invalid cap inputs mid-charge: applied `Self Use`, mode return required;
  - normal `Self Use`: no mode change.
- YAML parsed successfully and `git diff --check` was clean.

## Change

- Added `input_number.brain4_grid_cap_margin_kw = 1.0 kW`.
- Added `input_number.brain4_min_charge_kw = 1.0 kW`.
- Replaced the old cap with:

  `site_base = grid + battery_discharge - battery_charge`

  `headroom = max_grid - site_base - margin`

- Removed the 0.5 kW forced floor.
- Added fail-closed cap-input validation.
- Added separate `requested_desired` and `applied_desired` contracts:
  - `Hold` stops first and never writes;
  - stale data applies `Self Use`;
  - invalid/insufficient charge headroom refuses Force Charge entry and returns
    an active Force Charge to `Self Use`;
  - safety returns bypass cooldown.
- All actuator, audit and apply-event paths now use `applied_desired`; apply
  events retain both requested and applied modes plus cap diagnostics.
- Added native one-minute, stale-data, cap-unavailable and EV-start triggers.
- Updated `sensor.brain4_write_gate_open` attributes to distinguish normal mode
  changes from stale-data safety-return-only posture.

## Deployment and verification

1. Verified live inverter mode `Self Use`.
2. Set manual override `Hold`; verified the mode remained `Self Use`.
3. Backed up and deployed the single package. Live/local deployed SHA-256:
   `53f62202023934fba1552de3fb423497a66706c16638f0c0df1de2d8c936c435`.
4. `POST /api/config/core/check_config` returned:
   `{"result":"valid","errors":null,"warnings":null}`.
5. Reloaded `input_number`, re-read all Brain4 helpers, then reloaded `template`
   and `automation`.
   - All critical tuning values were unchanged.
   - New helpers appeared at 1.0 kW.
6. Allowed the one-minute trigger to run under `Hold` at 17:42.
   - `select.fox_work_mode` stayed `Self Use`.
   - `counter.brain4_apply_count` stayed 1230.
   - Last-action audit stayed unchanged.
7. Restored `Auto`.
8. First full live trace at 17:43:
   - `cap_inputs_valid=true`
   - `site_base_load_kw=3.737`
   - `charge_grid_headroom_kw=5.263`
   - `capped_charge_kw=5.3`
   - requested/applied/current all `Self Use`
   - no actuator write.
9. Emitted a non-actuating periodic decision snapshot. Recorder stored it at
   17:44:21 with `AUTO_SELF_USE`.
10. Ran the CSV exporter successfully: 232 rows in
    `/config/brain4_logs/brain4_2026-07-23.csv`; the new snapshot is present.
11. Final live checks:
    - armed `on`, shadow `off`, fresh `True`, manual `Auto`;
    - effective/live mode `Self Use`;
    - write gate `True`, `normal_mode_changes_allowed=true`,
      `safety_return_only=false`;
    - apply automation `on`, one-minute trigger active;
    - active work-mode writer count: exactly one;
    - twin decision/reason template count: 2;
    - no relevant HA `ERROR`, `TemplateError`, `UndefinedError` or Brain4 failure
      after reload.

## Documentation

Updated and published, with canonical/mirror/live SHA-256 parity:

- `docs/START_HERE.md`
- `docs/brain_v4/CURRENT_STATE.md`
- `docs/brain_v4/OPERATING_RUNBOOK.md`
- corresponding `/config/docs/` mirrors

Live document backups use suffix
`.bak_pre_grid_cap_safety_20260723_173934`.

## Deliberate limits and follow-up

- No artificial positive Force Charge was run.
- The generated CSV proves the post-reload event/export path. The new apply-only
  diagnostic columns will first appear when a natural mode apply or refused
  entry emits an apply event.
- Observe the next natural Force Charge/EV overlap. Confirm the apply trace/event
  contains the calculated cap and that site grid import remains below the
  configured 10 kW policy limit.
- Steps 2–4 and 6 from the reviewed plan were not executed.

## Rollback

Under verified `Self Use` → `Hold`, restore:

`/config/packages/brain4_apply.yaml.bak_pre_grid_cap_safety_20260723_173934`

Then run config validation, reload `input_number`, `template`, and `automation`,
verify live state, and restore `Auto`.
