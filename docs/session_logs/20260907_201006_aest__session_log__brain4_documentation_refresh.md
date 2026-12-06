# Session Log — Brain4 documentation refresh and historical routing

**Timestamp:** 2026-09-07 20:10:06 AEST

**AI-WRITE-SYNC:** `marigold-pipit-gyroscope-5928`

**Host/context:** Local Home Assistant workspace `/Users/rich/HomeAssistant`;
read-only live Home Assistant inspection through `ha` before documentation
mirroring. No configuration, helper, automation, service, or physical actuator
was changed.

## Scope

Refresh stale current-state documentation, identify historical material without
deleting it, and mirror the documentation/session-log changes to live `/config`.

## Baseline

- Observed previous marker `cedar-orbit-lantern-7314` from the newest session
  log `20260907_000000_aest__session_log__alarmo_stale_notifier.md`.
- New marker family `marigold-pipit-gyroscope` was absent from the worktree and
  all Git commit messages before the first edit.
- Canonical, local mirror, and live copies of `START_HERE.md`,
  `CURRENT_STATE.md`, and `HELPER_INVENTORY.md` were byte-identical before this
  transaction.

## Actions performed

- Added the 2026-09-07 20:01 AEST read-only live posture to `START_HERE.md` and
  `CURRENT_STATE.md`: controller state, freshness, bridge/load source, scorecard
  health, backup inventory, and dynamic EV ceiling.
- Corrected current text that still presented the pre-2026-07-28 12 A EV limit
  as live; the runtime hardware-reported ceiling was 32 A at the snapshot.
- Corrected the helper inventory summary from 61 to 63 active `brain4_*`
  helpers, matching the machine audit.
- Added `HISTORICAL_INDEX.md` to route readers between current operational docs,
  dated evidence, session logs, rollback copies, and the archived
  `Ground-Up-Model` tree.
- Labelled `Ground-Up-Model/README.md` as historical/offline so its 2026-05
  shadow-era guidance cannot be mistaken for deployable configuration.

## Files touched

- Local canonical: `docs/START_HERE.md`, `docs/brain_v4/CURRENT_STATE.md`,
  `docs/brain_v4/HELPER_INVENTORY.md`, `docs/brain_v4/HISTORICAL_INDEX.md`, and
  `docs/brain_v4/Ground-Up-Model/README.md`.
- Local/live mirror: `config/docs/START_HERE.md`,
  `config/docs/brain_v4/CURRENT_STATE.md`,
  `config/docs/brain_v4/HELPER_INVENTORY.md`,
  `config/docs/brain_v4/HISTORICAL_INDEX.md`, and this session log at
  `config/docs/session_logs/20260907_201006_aest__session_log__brain4_documentation_refresh.md`.
- Remote: the same mirrored documentation and session-log paths under `/config/docs/`.

## Validation evidence

- Read-only live snapshot: Brain4 armed, Auto, non-shadow, `Self Use`; fresh
  operational inputs; `SURPLUS` bridge by 18.18 kWh; all eight scorecard
  components healthy; ledger age 4.7 minutes; runtime EV maximum 32 A.
- A protected automatic backup from 05:07 AEST exists and includes Home
  Assistant and MariaDB; no restore was attempted.
- Pre-write canonical/local-mirror/live MD5 comparison passed for the three
  existing mirrored documents.
- Post-edit canonical/mirror parity passed for `START_HERE.md`,
  `CURRENT_STATE.md`, `HELPER_INVENTORY.md`, and `HISTORICAL_INDEX.md`.
- `python3 config/scripts/brain4_documentation_audit.py`: PASS (63 helpers,
  218 documented exact entity references).
- `git diff --check`: PASS.
- Initial staging was blocked because the sandbox protects `.git/index.lock`.
  Re-running the path-scoped `git add` through the approved repository Git path
  succeeded; no documentation content or live configuration was affected.

## Outcome

**PASS.** This is documentation-only work. Historical artefacts remain intact
and are now explicitly routed away from live operational use.

## Next actions

1. For future Brain4 work, begin with `START_HERE.md` and the new
   `HISTORICAL_INDEX.md`, then verify relevant live entities before acting.
2. Keep dated design/review files as evidence; add a newer status note rather
   than rewriting their historical conclusion.
3. Before a live control change, independently verify backup restoration and
   the relevant writer/entity set.
