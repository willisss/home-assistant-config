# Session log — Brain v5 shadow below-reserve recovery (v0.1.2, source only)

- **Timestamp:** 2026-11-23 07:37 AEST (live reads 07:20–07:35 AEST)
- **AI-WRITE-SYNC:** lichen-shrike-pylon-3061 (previous observed: saffron-ibis-turret-2749)
- **Work Item:** Story AB#459 (parent). No child Task created: this session has
  no Azure Boards access. Rich to create or assign one before PR review.
- **Host/context:** Claude Code in the HA SSH app container (`/config`), with
  read-only HA/Supervisor API; NUC `nuc-dev` (192.168.1.7) over SSH. Worktree
  `/home/rich/projects/ha-ado-brain5-reserve`, branch
  `work-item/459-brain5-below-reserve-recovery` from
  `origin/work-item/459-brain5-shadow-review` (5b4c3be). The existing
  `home-assistant-ado` checkout (branch 452) was not touched.
- **Scope:** Rich asked for the below-reserve defect to be fixed. App source,
  tests and `docs/brain_v5` only. No deployment, Core configuration, reload,
  restart, controller, helper or physical-device change.

## Actions performed

1. Read-only review: app logs (21–23 Nov), `sensor.fox_battery_soc` history,
   prior Brain5 session logs, NUC `AGENTS.md`, ADO agent operating contract,
   AI-write-sync and session-log protocols.
2. Access setup (approved by Rich): installed `openssh-client` in the HA SSH app
   container; created key `/data/home/.ssh/id_ed25519_nuc` with host alias
   `nuc`. Rich authorised it on the NUC restricted to `from="192.168.1.9"`
   with forwarding disabled.
3. Diagnosis: `sources.inventory()` raised `battery_outside_policy_envelope`
   whenever SoC < floor, or uncertainty-adjusted inventory (SoC − 1%) < floor,
   so SoC at exactly 10% was also refused. On 23 Nov SoC was 9–10% from about
   05:41 to 07:14 and every cycle was invalid (185 of 2,345 cycles, 21–23 Nov).
4. `planner.py`: new `lowest_allowed(energy, floor)` rule — at/above floor the
   floor holds; below it no discharge. Applied to the baseline and the DP
   transitions. Adds a below-floor recovery grid (empty when starting at or
   above the floor, so the state set is unchanged there). `validate()` now
   accepts `0 <= initial <= ceiling` with `floor <= ceiling`. Result adds
   `start_below_reserve` and `reserve_recovered_ts`.
5. `sources.py`: inventory clamped at 0 kWh; only `ceiling < floor` is refused.
6. Version 0.1.2 (`app.py`, `config.json`). DESIGN.md "Below-reserve start"
   paragraph and RUNBOOK.md "Update 0.1.2" section. Canonical acceptance
   criteria text (copied to ADO) unchanged.
7. Shared `assert_physical` test check generalised to the recovery rule
   (identical for starts at/above floor). Four new tests.

## Files touched

- NUC worktree: `apps/brain5_shadow/{planner.py,sources.py,app.py,config.json,tests/test_shadow.py}`,
  `docs/brain_v5/{DESIGN.md,RUNBOOK.md}`, this log at
  `config/docs/session_logs/20261123_073726_aest__session_log__brain5_below_reserve_recovery.md`.
- Live: this log mirrored to
  `/config/docs/session_logs/20261123_073726_aest__session_log__brain5_below_reserve_recovery.md`.
  `/addons/brain5_shadow` not changed.
- HA SSH app container: `/data/home/.ssh/{id_ed25519_nuc,id_ed25519_nuc.pub,config,known_hosts}`,
  symlink `/root/.ssh`; `openssh-client` package (not persistent across app rebuild).

## Validation evidence

- 24 of 24 tests pass on the NUC (Python 3.13.5); 4 new tests fail against the
  0.1.1 planner/sources (5 errors in a stripped temp copy; the fifth is the
  directory-scan test reacting to the copy's missing files).
- `py_compile`, JSON parse and `git diff --check` pass.
- Live read-only dry run against current HA states (GET only, bootstrap load
  profile): actual SoC 13% unchanged behaviour; SoC overridden to 9% and 10%
  both valid, `start_below_reserve=true`, zero below-floor discharge, floor
  regained by about 08:15 and 08:05; about 1 s per plan.
- Source SHA-256 prefixes: planner d25f6d38d61f6571, sources 4b1a6a5e3ca9d5c1,
  app d69fc12a835feb2b; policy unchanged 94e1a54cfce5aad5.

## Failures and recovery

- No ssh client or NUC route in the HA container initially; resolved via the
  approved key setup above. `nuc-dev` did not resolve; used the UniFi tracker IP.
- ssh read root's passwd home (`/root`), not `$HOME=/data/home`; symlinked.
- Supervisor app info via the HA MCP returned Unauthorized; the container's
  Supervisor token worked for read-only app info and logs. The app's private
  archive could not be read (no docker access).

## Outcome

PASS_WITH_NOTES — fix implemented, validated and pushed on a scoped branch.
Not deployed. Work Item Task and PR not created (no Azure Boards access here).

## Next actions

- Rich: create a Task under AB#459 and open the PR into
  `work-item/459-brain5-shadow-review`; review.
- After approval: copy the four changed app files to `/addons/brain5_shadow`,
  verify hash parity, reload the store and rebuild only `local_brain5_shadow`;
  confirm a valid cycle and note the deployment time for soak filtering.
- Score 0.1.2 cycles separately from 0.1.1 in the soak analysis.

## Rollback

Delete the branch/worktree. If later deployed: restore the 0.1.1 files from
5b4c3be and rebuild only `local_brain5_shadow`.
