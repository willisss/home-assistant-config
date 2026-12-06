# Session log — Brain v5 shadow soak-evidence fix (v0.1.1)

- **Timestamp:** 2026-11-14 08:15 AEST (update applied 07:52, verified 08:08)
- **AI-WRITE-SYNC:** copper-wren-sextant-5140 (previous observed: amber-finch-meridian-2907)
- **Work Item:** Azure Boards Task #472 (follows analysis Task #471)
- **Host/context:** Claude Code on Rich's Mac; repo branch
  `work-item/472-brain5-soak-evidence-fix`; live app source
  `/addons/brain5_shadow` and app `local_brain5_shadow`
- **Scope:** Rich asked for the v5 shadow defects to be fixed so the soak
  yields an accurate baseline. App source, tests, `docs/brain_v5` and an update
  of this one app. No Core configuration, reload, restart, controller, helper
  or physical-device change.

## Actions performed

1. Preflight: the five live app files matched the repository copy (commit
   f488159) byte for byte; recorded the four incumbent control-file hashes.
2. `sources.py`: the current-price age limit is now a policy value, 420 s
   (was a fixed 180 s). Amber reports once per five-minute interval; exact
   interval containment remains the test that a price is current.
3. `app.py`: each five-minute archive bucket keeps its first cycle and, if
   that was invalid, its first valid plan. The worker retries after 15 s while
   the blocker is the post-boundary price gap. The archive cap is a policy
   value, 80 MB/day (was a fixed 30 MB; a full day of valid snapshots is about
   32 MB). Version 0.1.1.
4. `planner.py`: `advisory_mode` is `Force Charge` only when the grid imports
   while the battery charges; solar-only charging is `Self Use`.
5. `policy.json`: four new keys for the values above. `config.json`: 0.1.1.
6. Three new tests (20 total). Updated `DESIGN.md` and `RUNBOOK.md`.
7. Copied the six changed files to `/addons/brain5_shadow`, verified hash
   parity, reloaded the app store and updated only `local_brain5_shadow`
   through Supervisor.

## Files touched

- Local: `apps/brain5_shadow/{app.py,planner.py,sources.py,policy.json,config.json,tests/test_shadow.py}`,
  `docs/brain_v5/{DESIGN.md,RUNBOOK.md}`, this log.
- Remote: the same six app files under `/addons/brain5_shadow/`; this log at
  `/config/docs/session_logs/20261114_081500_aest__session_log__brain5_soak_evidence_fix.md`.
- Azure Boards: Task 472.

## Validation evidence

- 20 of 20 tests pass; Python compilation and JSON parsing pass.
- Live and local SHA-256 match for all six copied files.
- App state `started`, version 0.1.1, no update pending; `/data` profile and
  archive preserved.
- First 16 minutes: 17 `observing`, 1 `current_price_interval_invalid`
  (0.1.0 overnight: 338 valid of 516). Four of four archive buckets hold a
  valid plan (0.1.0: 18 valid of 108 snapshots).
- At 08:08 the advice was `Self Use` with 2.66 kW PV, 0.36 kW demand, +2.30 kW
  battery and 0.00 kW import; 0.1.0 reported `Force Charge` for the same shape.
- Source digest `597639b084c96760387d2f16a14cd088c4e35121c225d2fff0aaef2dd78874ac`;
  policy digest `3bdc93c37a38d42657963324c03fab2716e3c9c6d6649081479b5e353ac94f1d`.
- Incumbent hashes unchanged before and after: `brain4_apply.yaml` 97072350…,
  `brain4_shadow.yaml` 9204eaa3…, `ev_charge_guard.yaml` c17fe1be…,
  `ev_modulation_shadow.yaml` 271e95d9….

## Failures and recovery

- A new archive test first assumed the fixture price stayed valid into the
  next bucket; the fixture interval ends there. Corrected the assertion.
- The first `ha` call had no API token in a non-login shell; sourced the
  documented profile script and repeated it.

## Outcome

PASS_WITH_NOTES. The shadow now records a valid plan in each five-minute
bucket. The deployment preceded PR review, as an isolated shadow update that
Rich requested directly; the branch is committed locally and not pushed.

## Next actions

- Count the 14-day soak from 2026-11-14 08:00 AEST; filter the archive on
  `version` 0.1.1.
- Check validity and archive size after a full day, including the evening.
- Push the branch and open the PR when Rich wants it reviewed.
- Not changed: the advisory mode still cannot express feed-in priority or a
  held battery, and the plan's end-of-horizon buy-back remains.

## Rollback

Restore the five app files from commit f488159 to `/addons/brain5_shadow`,
reload the store and rebuild only `local_brain5_shadow`. No Core or device
action is needed.
