# Paired-carry review-label correction

**Timestamp:** 2026-08-09 22:02:21 AEST
**AI-WRITE-SYNC:** `verdant-kestrel-umbrella-6427`

## Context and scope

Correct the three P2 review notes identified by the 2026-08-09 bounded
paired-carry re-review. This is offline replay/documentation work only: no Home
Assistant package, helper, entity, automation, service call, decision consumer
or actuator was created or changed.

## Sync and baseline

- Observed prior marker: `cochineal-redshank-quillon-7462` from commit
  `85c6d52b04ae26467c1d8f7a958fed58c5a60625`.
- New marker: `verdant-kestrel-umbrella-6427`; its word family was checked
  against the worktree and all commit messages before writing.
- The required full `scripts/sync-ha-down.sh` was attempted but sandbox network
  isolation blocked it. An escalated retry was rejected because its broad
  `rsync --delete` scope exceeded this documentation-only change.
- Recovery: a read-only, path-scoped MD5 comparison proved the two affected
  live documents match `config/docs/`; both local canonical/mirror pairs were
  byte-identical.
- Baseline `python3 config/scripts/brain4_documentation_audit.py`: PASS
  (63 active Brain4 helpers; 218 documented exact entity references).

## Files changed

- `scripts/brain4_carry_replay.py`
- `docs/brain_v4/paired-carry-engine-implementation-20260806.md`
- `config/docs/brain_v4/paired-carry-engine-implementation-20260806.md`
- `docs/brain_v4/paired-carry-engine-review-fixes-20260807.md`
- `config/docs/brain_v4/paired-carry-engine-review-fixes-20260807.md`

## Changes

- Corrected the fixture assertion count from 161 to 168.
- Corrected causal status to three active fail-closed reasons plus two resolved
  replay gaps; causal profit and robustness values remain null.
- Corrected replay labels to describe exact Recorder sell intervals and a
  per-candidate as-known trailing-seven-day Step-3 load profile.

## Validation

- `python3 config/scripts/test_brain4_carry_engine.py`: PASS, 168 assertions,
  0 failures across 28 fixture groups.
- `python3 -m py_compile scripts/brain4_carry_replay.py`: PASS.
- `python3 config/scripts/brain4_documentation_audit.py`: PASS.
- Canonical/mirror parity for both edited documents: PASS.
- Static check found none of the superseded 161/five-reason/future-fitted/
  30-minute-assumption labels in the edited surfaces: PASS.

## Outcome

**PASS.** Offline review labels now match the current replay behavior. No
controller behavior changed.

## Rollback

Revert this path-scoped commit, then restore the two live documentation files
from their Git version if required. The replay is offline-only and has no HA
runtime consumer.

## Next actions

1. Commit and push this path-scoped documentation/replay-label correction.
2. Reproduce the frozen replay in a separately provisioned read-only analysis
   environment before refreshing its regression claim.
