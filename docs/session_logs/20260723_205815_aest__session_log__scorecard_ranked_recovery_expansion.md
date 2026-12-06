# Session log — unified scorecard ranked/recovery expansion

## Timestamp

2026-07-23 20:58:15 AEST

## Host/context

- Live Home Assistant: `ha` / `192.168.1.9`
- Repository: `/Users/rich/HomeAssistant`, branch `main`
- Starting HEAD: `c72c0c487c8e4c17c0af02c7a859df75cf22c581`
- Live host was treated as source of truth; `scripts/sync-ha-down.sh` ran first.
- The sync returned the known rsync exit 23 for protected runtime/audit files.
- The pre-existing tracked
  `config/zigbee2mqtt/coordinator_backup.json` change and unrelated backup/
  runtime files were preserved and excluded.

## Scope

Expand the observation-only unified shadow scorecard to include the exact ranked
engine and EV reserve-recovery shadow. This session did not change Brain4
decision logic, inverter work mode, EV charging policy, Tesla current, recovery
policy, ranked-engine behaviour or any actuator.

## Baseline

- `sensor.brain4_shadow_scorecard`: `building`, 6/6 healthy, no attention
  reasons, four existing maturity blockers.
- `sensor.brain4_ranked_shadow`: `buy=off sell=off`, status/reason `ok`,
  fresh, with 11 current buy schedule rows.
- `sensor.ev_reserve_recovery_shadow`: `target_reached`, healthy at 56%,
  recovery 0 kWh, source coordination false, strict current 0 A.
- `select.fox_work_mode` and Brain4 decision: `Self Use`.
- `number.eva_charge_current`: 0 A.

## Actions performed

1. Read the Home Assistant best-practice skill plus safe-refactoring and
   YAML-only integration references.
2. Synced the live host, verified the working-tree baseline, inspected all
   existing scorecard/ranked/recovery consumers, and captured current HA state.
3. Backed up the live scorecard script/package.
4. Added `ranked` and `ev_recovery` to scorecard component health:
   - ranked freshness boundary 3 minutes and current `fail_closed` treated as
     unhealthy;
   - recovery freshness boundary 30 minutes;
   - recovery isolation-contract verification for `shadow_only`, both feed
     flags and `actuation_path`.
5. Added distinct-day ranked evidence: observation, completed, eligible,
   zero-eligible and fail-closed days.
6. Added distinct-day EV-recovery evidence: observation, natural episodes,
   planned, policy-opportunity, strict-opportunity, source-blocked and uncovered
   days.
7. Aggregated the ranked 60-second stream and recovery evidence to one compact
   SQL row per local day, avoiding unbounded transfer of large JSON attributes
   as the 35-day history fills.
8. Added current ranked budget/spend/window/schedule attributes and current EV
   recovery policy/SoC/latch/energy/deadline/forecast/blocker/current attributes.
9. Added maturity blockers for the ranked three-day soak, seven recovery
   observation days, one natural episode, the departure contract and source
   coordination. Expected blockers leave healthy infrastructure at `building`.
10. Added attention/degradation checks for unhealthy recovery inputs, policy
   revision mismatch, non-zero strict output without source, ranked
   `fail_closed`, and recovery isolation-contract breach.
11. Extended the scorecard regression suite from four to eight tests.
12. Dry-ran both candidate revisions inside the HA core container against live
    Recorder before deployment.
13. Deployed the scorecard script/package, validated HA configuration and
    reloaded only `command_line`.
14. Corrected ranked script/package comments to acknowledge the scorecard and
    recovery comparison as analytical consumers while preserving no live-control
    consumer.
15. Updated and published canonical handoff, current-state, runbook, scorecard
    design and recovery design references.

## Backups

- `/config/scripts/brain4_shadow_scorecard.py.bak_pre_ranked_recovery_20260723_204956`
- `/config/packages/brain4_shadow_scorecard.yaml.bak_pre_ranked_recovery_20260723_204956`
- `/config/scripts/brain4_ranked_engine.py.bak_pre_scorecard_consumer_20260723_2055`
- `/config/packages/brain4_ranked_shadow.yaml.bak_pre_scorecard_consumer_20260723_2055`
- `/config/docs/scorecard_ranked_recovery_docs.bak_pre_expand_20260723_2056.tgz`

## Files touched

Live:

- `/config/scripts/brain4_shadow_scorecard.py`
- `/config/packages/brain4_shadow_scorecard.yaml`
- `/config/scripts/brain4_ranked_engine.py` (comments only)
- `/config/packages/brain4_ranked_shadow.yaml` (comments only)
- `/config/docs/START_HERE.md`
- `/config/docs/brain_v4/CURRENT_STATE.md`
- `/config/docs/brain_v4/OPERATING_RUNBOOK.md`
- `/config/docs/brain_v4/shadow-scorecard-design.md`
- `/config/docs/brain_v4/ev-reserve-recovery-shadow-design.md`
- `/config/docs/session_logs/20260723_205815_aest__session_log__scorecard_ranked_recovery_expansion.md`

Repository:

- mirrored versions of the live files above
- `docs/brain_v4/Ground-Up-Model/tests/test_brain4_shadow_scorecard.py`
- canonical documentation copies listed above
- this mirrored session log

## Validation evidence

- Scorecard unit suite: PASS, 8 tests.
- Ranked-engine oracle: PASS, 44 checks.
- EV reserve-recovery oracle: PASS, 39 checks.
- Python compilation: PASS.
- `git diff --check`: PASS.
- Candidate live-Recorder dry run: PASS, JSON output, no writes.
- Bounded daily-aggregation live dry run: PASS in about 6 seconds.
- Home Assistant configuration checks: `valid`.
- Narrow reload only: `command_line.reload`.
- First expanded live scorecard:
  - state `building`, followed by `attention` when a real input failed;
  - 8/8 components healthy;
  - no unhealthy components;
  - initially no attention reasons; final reason
    `ev_recovery_inputs_unhealthy`;
  - `error: null`;
  - ranked status/reason `ok`;
  - ranked 11 buy / 0 sell schedule rows;
  - ranked observation days 1, completed days 0;
  - recovery initially `target_reached`, then `invalid` after Fleet location
    became unavailable; policy `ev-recovery-v1`;
  - recovery current SoC 56%, target 50%, strict current 0 A;
  - recovery observation days 1, natural episodes 0;
  - source coordination false, strict current 0 A.
- New maturity blockers correctly include:
  - fewer than three ranked completed days;
  - no completed eligible/zero-eligible ranked pair yet;
  - fewer than seven EV-recovery observation days;
  - no natural recovery episode;
  - default departure contract;
  - source coordinator not ready.
- Scorecard entity consumer grep: no live package/automation consumers.
- Scorecard package action/service/target grep: no hits.
- Recovery references: own engine plus unified scorecard only.
- Ranked references: own package/engine plus recovery comparison and unified
  scorecard only.
- Work-mode positive control: `brain4_apply.yaml` only.
- No matching scorecard/command-line errors in recent HA logs.
- At 20:59, before the final scorecard reload, Fleet-backed
  `device_tracker.eva_location` and `number.eva_charge_current` became
  `unavailable`. TeslaMate still fused SoC/plug at 56%/on.
- The recovery shadow failed closed with `location_invalid`; a targeted
  scorecard refresh correctly surfaced `ev_recovery_inputs_unhealthy`.
- Final Brain4/FoxESS: decision and work mode both audited `Force Charge`,
  entered independently at 21:00.
- Final Tesla Fleet current entity: `unavailable`; recovery strict command: 0 A.
- No positive-current, inverter or work-mode test was manufactured.
- No `.storage` file was edited.

## Outcome

**PASS**

Future “how are we doing?” reviews now receive ranked scheduling and EV
reserve-recovery health/maturity in the unified scorecard headline. Expected
promotion gaps are visible without being misclassified as infrastructure
failures. All control paths remain unchanged.

## Next actions

1. Let the scorecard accumulate at least three completed ranked days, including
   one eligible and one zero-eligible day.
2. Let EV recovery accumulate seven observation days and record the next natural
   <=35% episode.
3. Treat the missing departure contract and source coordinator as explicit
   design work, not sensor-health defects.
4. Continue to inspect the owning ranked/recovery entity whenever the scorecard
   reports a blocker; the headline is not cutover authority.
