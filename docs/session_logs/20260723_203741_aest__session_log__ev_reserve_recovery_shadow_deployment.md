# Session log — EV reserve-recovery isolated shadow deployment

## Timestamp

2026-07-23 20:37:41 AEST

## Host/context

- Live Home Assistant: `ha` / `192.168.1.9`
- Repository: `/Users/rich/HomeAssistant`, branch `main`
- Starting HEAD: `222ebe51a3385313a530c5e7e4a61a75d37e46ce`
- Live host was treated as source of truth; `scripts/sync-ha-down.sh` ran first.
- The sync returned the known rsync exit 23 for protected runtime/audit files.
- The pre-existing tracked change
  `config/zigbee2mqtt/coordinator_backup.json` and unrelated untracked backups
  were preserved and excluded.

## Scope

Deploy the previously audited 35% -> 50% EV reserve-recovery policy as a
replayable, persistent and strictly isolated observation shadow. This session
did not change the live 55% immediate reserve, 80% ordinary EV target, live
0-12 A writer, Brain4 thresholds, FoxESS work-mode logic or any actuator.

## Baseline

- Brain4 armed `on`, live shadow mode `off`, manual override `Auto`, data and
  forecast healthy, write gate open.
- `select.fox_work_mode`: `Self Use`; Brain4 decision: `Self Use`.
- Tesla home/plugged at fused SoC 56%; live target/requested/actual current
  0 A / 0 A / 0 A and charger power 0 kW.
- Existing ranked replacement shadow was fresh/healthy and isolated.
- `sensor.ev_reserve_recovery_shadow` did not exist.
- Live Amber forecast exposed mixed 5/30-minute exact boundaries through the
  overnight horizon.

## Actions performed

1. Read the current handoff/current-state/runbook and Home Assistant
   best-practice guidance for safe refactoring, helpers, templates and YAML-only
   integrations.
2. Audited the recovery policy, EV signals, Recorder persistence contract,
   exact Amber interval surfaces, ranked-shadow boundary and all intended
   actuator exclusions.
3. Implemented `/config/scripts/ev_reserve_recovery_shadow.py`, a SELECT-only
   Recorder engine with no HA token and JSON-only output.
4. Implemented one 15-minute `command_line` sensor in
   `/config/packages/ev_reserve_recovery_shadow.yaml`. No automation, action,
   target, helper or shell-command service was added.
5. Added a 39-check pure oracle suite and a SELECT-only retained-history replay
   harness.
6. Replayed 30 price nights and all retained low-SoC plug arrivals.
7. Staged the script, found and corrected a hard-price/hysteresis edge case,
   reran all tests, and retained the pre-correction script backup.
8. Proved static isolation with forbidden-string greps, consumer greps,
   Lovelace checks and a positive control against the known Brain4 actuator.
9. Deployed the package, obtained a valid HA configuration check, reloaded only
   `command_line`, and updated the entity once to prove Recorder restoration.
10. Re-verified live shadow output, EV current, Brain4/FoxESS posture, logs and
    configuration validity.
11. Updated and published the canonical handoff, current-state, runbook and
    recovery design, including replay caveats and promotion blockers.

## Policy implemented

- Revision `ev-recovery-v1`.
- Two healthy scans at/below 35% latch recovery; two scans at/above 50%
  release it.
- Emergency entry at/below 20% targets 25% immediately, after which normal
  recovery continues toward 50%.
- Recorder restoration persists latch/plan across restart and midnight, with
  policy-revision and vehicle-episode invalidation.
- Exact 21:00-06:00 mixed-duration interval selection with 15-minute reserve.
- Price tiers: 20c preferred, 21c soft fallback, 25c absolute ceiling.
- Conservative planning power: recent physical 12 A evidence, capped at
  2.3 kW, with 2.3 kW fallback.
- Replan only for at least AUD 0.10 expected saving; 20-minute segment hold,
  bypassed by a hard-price breach.
- Laundry `Idle`: up to 12 A; `Active`: 6 A/half power; `Heavy`: blocked.
- Source coordination is deliberately not ready, so strict live output cannot
  propose current even when a counterfactual price segment is active.

## Replay evidence

Price-night replay:

- 30 nights scored; 30 complete forecast horizons.
- Simulated target success: 30/30.
- Preferred 20c tier: 28 nights; 21c soft tier: 2; 25c absolute tier: 0.
- Median realised energy cost: AUD 2.04.
- Median missed-cheaper regret: AUD 0.042.
- Actual price exceeded the selected forecast ceiling on 10 nights. The live
  engine replans and the hard-price bypass is unit tested, but this remains a
  live-soak calibration item.
- Recorder writes: 0; replay path: SELECT-only.

Plug-arrival replay:

- 32 plug events over the query period; 2 arrived at/below 35%.
- 2026-07-11 15:50 at 32%: 14.0 kWh grid recovery, no departure conflict.
- 2026-07-12 12:03 at 35%: 11.667 kWh grid recovery; the car departed at 14:34,
  before a ranked overnight plan could complete.
- Uncovered low-SoC arrivals by forecast capacity: 0.
- Early departures before planned completion: 1.

The early departure proves that a trustworthy departure/deadline input is a
promotion requirement.

## Backups

- `/config/scripts/ev_reserve_recovery_shadow.py.bak_pre_hard_price_hysteresis_20260723_2028`
- `/config/docs/ev_reserve_recovery_shadow_docs.bak_pre_deploy_20260723_2031.tgz`

The package target was new and confirmed absent before deployment.

## Files touched

Live:

- `/config/scripts/ev_reserve_recovery_shadow.py`
- `/config/packages/ev_reserve_recovery_shadow.yaml`
- `/config/docs/START_HERE.md`
- `/config/docs/brain_v4/CURRENT_STATE.md`
- `/config/docs/brain_v4/OPERATING_RUNBOOK.md`
- `/config/docs/brain_v4/ev-reserve-recovery-shadow-design.md`
- `/config/docs/session_logs/20260723_203741_aest__session_log__ev_reserve_recovery_shadow_deployment.md`

Repository:

- `config/scripts/ev_reserve_recovery_shadow.py`
- `config/packages/ev_reserve_recovery_shadow.yaml`
- `docs/brain_v4/Ground-Up-Model/tests/test_ev_reserve_recovery_shadow.py`
- `scripts/ev_reserve_recovery_replay.py`
- `docs/START_HERE.md`
- `docs/brain_v4/CURRENT_STATE.md`
- `docs/brain_v4/OPERATING_RUNBOOK.md`
- `docs/brain_v4/ev-reserve-recovery-shadow-design.md`
- the mirrored copies of those docs and this session log

## Validation evidence

- Python compilation: PASS.
- Pure oracle suite: PASS, 39 checks.
- `git diff --check`: PASS.
- Live configuration checks before and after deployment: `valid`.
- Narrow reload only: `command_line.reload`.
- First live state:
  - state `target_reached`;
  - policy `ev-recovery-v1`;
  - current SoC 56%;
  - recovery stored/grid requirement 0.0/0.0 kWh;
  - ordinary 80% opportunity 16.8 kWh stored / 18.667 kWh grid;
  - persistence `restored`;
  - inputs healthy, no engine error;
  - `shadow_only: true`;
  - `feeds_ev_control: false`;
  - `feeds_brain4_decisions: false`;
  - `actuation_path: none`;
  - source coordinator false;
  - blocker `source_coordination_not_ready`;
  - `would_charge_now: false`;
  - `would_command_amps: 0`.
- Final control posture:
  - Brain4 shadow mode `off`, manual `Auto`;
  - Brain4 decision and `select.fox_work_mode` both `Self Use`;
  - `number.eva_charge_current` 0 A.
- Consumer grep found only the engine's own entity identity constant.
- Forbidden actuator/service grep returned no hits.
- Lovelace recovery-entity grep returned no hits.
- Positive control still found the live Brain4 actuator references.
- No matching `ev_reserve` or `command_line` errors in Home Assistant logs.
- No positive EV charging or inverter command was manufactured.
- No `.storage` file was edited.

## Outcome

**PASS WITH PROMOTION BLOCKERS**

The 35% -> 50% policy is now running on Home Assistant as an isolated,
persistent observation shadow. It cannot command the Tesla, inverter or Brain4.
The current live 55% -> 80% behaviour is unchanged.

## Next actions

1. Leave the shadow isolated and observe normal 15-minute updates plus the next
   natural low-SoC episode.
2. Add a trustworthy departure/deadline contract and replay the proven
   same-day-departure case before proposing live use.
3. Commission the ordered dedicated circuit or retain the laundry block/de-rate.
4. Build the site/source coordinator with measured import, battery direction,
   12 A and cumulative-kWh caps while preserving Brain4 as sole work-mode writer.
5. Design an atomic branch-aware target/top-up migration so recovery ends at
   50% without changing the separate ordinary 80% opportunity.
6. Review forecast-vs-actual ceiling breaches during soak and require explicit
   approval for any later cutover.
