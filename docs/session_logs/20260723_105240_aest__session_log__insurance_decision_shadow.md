# Session log — Brain4 insurance decision shadow

**Date:** 2026-07-23 10:52 AEST
**Scope:** build and deploy an isolated, persistent/hysteretic ranked-price
insurance decision shadow
**Actuation change:** none

## Request and safety boundary

Build a new `insurance_decision_shadow` showing exactly when, how much and to
what SoC it would charge, with persistence, hysteresis and ranked-price
selection. The user explicitly required the new logic to remain isolated.

The live host was re-synced first. The two proposed live targets were confirmed
absent, avoiding an entity/file collision. The existing dirty mirror artifacts
were preserved. No `.storage` file was edited.

## Files and entities

New live files:

- `/config/scripts/brain4_insurance_decision_shadow.py`
- `/config/packages/brain4_insurance_decision_shadow.yaml`

Existing live file updated:

- `/config/scripts/brain4_shadow_scorecard.py`

Backup:

- `/config/scripts/brain4_shadow_scorecard.py.bak_pre_insurance_decision_shadow_20260723_1055`

New entity:

- `sensor.brain4_insurance_decision_shadow`

The scorecard now monitors six components, adding `insurance_decision`.

## Implemented policy

- Recorder/MariaDB SELECT-only engine; no HA token or service path.
- Latch restored from the sensor's own previous Recorder attributes only within
  the same Brisbane `decision_date`; it cannot carry into tomorrow.
- Entry persistence: two consecutive healthy daylight scans with risk >=40%,
  recommendation >=1.0 kWh and target not reached.
- Release persistence: two consecutive scans with risk <=20%, recommendation
  <=0.5 kWh, or target reached.
- Risk between 20% and 40% holds the previous latch.
- Missing/stale/error/low-confidence data cannot propose charging;
  `invalid_hold` preserves audit state but forces `would_charge_now: false`.
- The recommendation is re-capped against current fast battery kWh, source
  target SoC, 40 kWh capacity, RTE and a 15 kWh maximum.
- Ranked slots are selected cheapest-first (time breaks ties), then displayed
  chronologically. Current-slot capacity uses only remaining minutes.
- Eligible slots are bounded to today's 09:00-16:00 insurance window and never
  beyond the solar source daylight endpoint.
- Output includes proposed/planned grid and stored kWh, target SoC, charge power,
  duration, slot ranks/prices/timestamps, estimated cost, uncovered kWh, next
  start, final end and `would_charge_now`.
- The package defines exactly one `command_line` sensor and no helper,
  automation, action, service or target.

## Validation and live evidence

- focused policy tests: 9/9 pass
- insurance/scorecard/solar/statistical suite: 30/30 pass
- Python compile: pass
- YAML parse: pass
- `git diff --check`: pass
- pre-deployment live-Recorder dry run: healthy, `error: null`
- Home Assistant full config check: `CHECK_CONFIG_VALID`
- narrow reload: `command_line.reload` only; no restart
- deployed script/package hashes exactly matched local source
- decision-consumer grep: clean
- solar unexpected-consumer grep: clean
- decision actuator/service grep: clean
- active work-mode writer grep: `brain4_apply.yaml` only
- relevant HA log sweep: no Brain4/decision/scorecard error; one unrelated
  Deebot authentication/version error remained

The first installed row at 10:50 AEST was healthy and latched. The 10:51 refresh
read it back as `previous_latched: true`, transition `held`, proving persistence
across a `command_line` reload. Latest verified decision evidence:

- source risk 56.8%, confidence `medium`, all input ages healthy
- battery 17.482 kWh / 43.7%
- proposed and fully planned 14.907 grid kWh, 13.118 stored kWh
- target 76.5% SoC at observed 7.8 kW; 114.7 minutes
- four 3c/kWh slots, 12:00 through 13:54; estimated $0.447
- state `waiting_ranked_buy`, `would_charge_now: false`, `error: null`
- scorecard 6/6 components healthy; its `attention` state was solely known
  historical unaudited work-mode transitions in the rolling 24-hour audit

At verification, `select.fox_work_mode` was `Force Charge`, but Recorder showed
the audited Brain4 transition began at 10:25, 25 minutes before the new entity
existed. Armed was on, live shadow mode off, manual override `Auto`, and
`sensor.brain4_data_fresh` was `True`. The new shadow did not and structurally
could not cause the live charge.

The first direct-core reload attempt returned HTTP 401 because a Supervisor
token is not accepted directly by core. The same narrow request through the
supported Supervisor proxy returned HTTP 200. No broader reload was used.

### Final same-day latch hardening

A final review identified that a persistent latch should survive reload/restart
only within the same Brisbane insurance day. `decision_date` was added to the
recorded contract, and restoration now requires an exact local-date match. This
prevents yesterday's high-risk latch from arming tomorrow before two new scans.

Backups before the hardening update:

- `/config/scripts/brain4_insurance_decision_shadow.py.bak_pre_daily_latch_scope_20260723_1056`
- `/config/packages/brain4_insurance_decision_shadow.yaml.bak_pre_daily_latch_scope_20260723_1056`

The full config check passed again and only `command_line` was reloaded. The
first reload intentionally rejected earlier undated rows and showed `arming`
with no proposal. Because a command-line domain reload inserts an `unavailable`
row, two normal source-only `homeassistant.update_entity` calls were then used
to reproduce scheduled healthy scans without another domain reset. The decision
entered on scan two, then a decision-only update restored the dated latch as
`previous_latched: true`, transition `held`. Final verified output was 14.982
kWh to 79.2% SoC, `waiting_ranked_buy`, `would_charge_now: false`, `error: null`;
scorecard health remained 6/6. Final hashes and every isolation/single-writer
check remained clean.

## Documentation

Canonical and live copies were updated for:

- `docs/START_HERE.md`
- `docs/brain_v4/CURRENT_STATE.md`
- `docs/brain_v4/OPERATING_RUNBOOK.md`
- `docs/brain_v4/HELPER_INVENTORY.md`
- `docs/brain_v4/solar-sufficiency-shadow-design.md`
- `docs/brain_v4/shadow-scorecard-design.md`
- new `docs/brain_v4/insurance-decision-shadow-design.md`

The design describes structural isolation, policy/status meanings, persistence,
ranked allocation, tests, rollback and the evidence/replay/guard requirements
for any explicitly approved future canary. This deployment is observation only.
