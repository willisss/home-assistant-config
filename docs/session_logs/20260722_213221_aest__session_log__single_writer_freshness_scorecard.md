# Session log — Brain4 single-writer audit, forecast freshness and scorecard

**Date:** 2026-07-22 21:32 AEST
**Scope:** three authorized improvements: investigate work-mode excursions and
remove the confirmed bypass writer; make Solcast freshness relevance-aware after
sunset; add an isolated unified shadow scorecard. No Brain4 threshold, EV-control,
inverter setpoint, `.storage`, or shadow cutover change.

## Baseline and worktree

The mandatory handoff docs and sync checklist were read and live state was checked
before changes. Baseline/final posture remained:

- `input_boolean.brain4_controller_armed`: `on`
- `input_boolean.brain4_shadow_mode`: `off`
- `input_select.brain4_manual_override`: `Auto`
- `select.fox_work_mode`: `Self Use`
- `sensor.brain4_data_fresh`: `True`
- `sensor.brain4_ledger_age`: about 1–2 minutes
- `sensor.ev_shadow_target_amps`: 0 A, branch `unplugged`

The repository was not fully clean before this scope: an unrelated changing
`config/zigbee2mqtt/coordinator_backup.json` and untracked backup artifacts from
the immediately preceding solar-shadow deployment were present. They were
preserved and excluded from this commit.

## 1. Work-mode forensic result and single-writer fix

Recorder transition/context/service-call reconstruction found seven legitimate
Brain4 Force Charge intervals on 2026-07-22: five `BRIDGE_SHORT` and two
`PRE_CHARGE`. Their transitions matched
`input_datetime.brain4_last_action_at`; no bridge threshold was changed.

Two exceptions were explained:

1. 11:06:26 `Self Use -> Back-up -> Self Use` lasted 30 seconds, had no parent,
   user, automation or service-call context, began six seconds after a valid
   Brain4 Force Charge exit, and reverted on the next Modbus poll. This is most
   consistent with an inverter/integration readback transient.
2. 14:36:01 `Self Use -> Force Charge` matched parent context for
   `automation.force_buy_when_price_0_04` after Amber buy price fell to $0.03.
   Recorder captured `select.select_option` targeting `select.fox_work_mode`.
   This was a real legacy writer bypassing Brain4.

Removed from `/config/automations.yaml`:

- id `1770437493970`, alias `Force Buy when price <$0.10` (active and last
  triggered 14:36); and
- id `force_sell_export_cooldown_v3`, alias `Force sell for Export > $0.20`
  (disabled, but retained a direct Force Discharge/Self Use path).

After `automation.reload`, their registry-restored entities read `unavailable`;
they are not loaded and cannot execute. `.storage` was not edited. The live
positive-control grep now returns exactly one work-mode target:
`/config/packages/brain4_apply.yaml`.

Backup:
`/config/automations.yaml.bak_pre_single_writer_freshness_scorecard_20260722_2122`.

## 2. Relevance-aware forecast freshness

`sensor.brain4_forecast_data_fresh` in
`/config/packages/brain4_shadow.yaml` now:

- always requires current Amber buy and sell forecasts;
- requires Solcast-today before dawn and during daylight;
- ignores Solcast-today after sunset, when no production remains that day; and
- fails conservatively by requiring Solcast if the sun state is invalid.

New evidence attributes are `required_entities`, `ignored_entities`,
`solar_relevance`, and `max_age_min`. At 21:28 the live sensor rendered `True`,
`solar_relevance: post_sunset_ignored`, Amber-only required entities, and Solcast
in the ignored list. Operational `sensor.brain4_data_fresh` stayed `True`; its
main hard-gate behavior was otherwise unchanged.

Backup:
`/config/packages/brain4_shadow.yaml.bak_pre_single_writer_freshness_scorecard_20260722_2122`.

## 3. Unified observation-only scorecard

Added:

- `/config/scripts/brain4_shadow_scorecard.py`
- `/config/packages/brain4_shadow_scorecard.yaml`
- `sensor.brain4_shadow_scorecard`
- repo regression test
  `docs/brain_v4/Ground-Up-Model/tests/test_brain4_shadow_scorecard.py`
- canonical design `docs/brain_v4/shadow-scorecard-design.md`

The engine performs SELECT-only Recorder/statistics analysis, has no HA token,
and the package defines no automation/action/service/target. No live package
consumes the entity.

First live result at 21:28 AEST:

- state `attention`, `error: null`
- 5/5 components healthy; ledger age 1.1 minutes, 9 tranches
- load outcomes 1; price outcomes 1 (too young for conclusions)
- solar calibration 29 days; archive one snapshot/two target days
- EV observed 24.0 h; mean absolute divergence 3.95 A; divergent 380.1 min
- 18 work-mode transitions, 9 non-Self-Use starts, 3 unaudited transitions,
  3 short non-Self-Use segments

The three unaudited rows are the two Back-up transient edges and the now-removed
legacy Force Charge. `attention` is therefore correct until those rows age out of
the rolling 24-hour window. This is historical evidence, not a current writer.

## Validation, reload and final evidence

- Python compile: pass
- YAML parse (`automations`, live decision package, scorecard package): pass
- `git diff --check`: pass
- scorecard + statistical + solar regression suite: 19/19 pass
- live dry-run against MariaDB: `error: null`
- Home Assistant config check: `valid`, no errors/warnings
- narrow reloads only: `template.reload`, `command_line.reload`,
  `automation.reload`; no restart
- recent HA container error sweep: no matches
- all four deployed config hashes matched local source
- all five published canonical doc hashes matched live `/config/docs` copies
- scorecard isolation/consumer/action greps: clean
- sole-writer grep: `brain4_apply.yaml` only

Documentation updated: `README.md`, `docs/START_HERE.md`,
`docs/brain_v4/CURRENT_STATE.md`, `docs/brain_v4/OPERATING_RUNBOOK.md`,
`docs/brain_v4/HELPER_INVENTORY.md`, and the new scorecard design. Existing live
docs were backed up with suffix
`.bak_pre_scorecard_20260722_213146` before publication.

## Future use

Use the scorecard for triage, then inspect the owning shadow. Require distinct
completed days, calibrated coverage/probability skill, a full side-effect replay,
bounded integration behind a feature flag, and explicit cutover approval. It must
not feed Brain4 directly. For chatter, unaudited transitions are a writer or
integration investigation; fully audited transitions are candidates for replay
and only then conservative hysteresis tuning.

## Rollback

Restore the two `.bak_pre_single_writer_freshness_scorecard_20260722_2122`
config files and remove the two new scorecard files, validate, then reload
`template`, `command_line`, and `automation`. For a later rollback, prefer
reverting this git commit to avoid overwriting intervening automation edits.
No database or `.storage` rollback is required.
