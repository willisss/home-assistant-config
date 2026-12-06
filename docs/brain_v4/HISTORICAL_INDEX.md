# Brain4 Documentation Status Index

**Status:** current routing aid, refreshed 2026-09-07.

The repository deliberately preserves decisions, replays, reviews, backup
copies, and session logs. They are evidence, not automatically current
instructions. Do not delete or rewrite historical material merely because a
later implementation superseded it.

## Use these first for live work

1. `docs/START_HERE.md` — current live posture and safety boundaries.
2. `docs/brain_v4/CURRENT_MODEL.md` — concise current decision and authority
   map without historical narrative.
3. `docs/brain_v4/CURRENT_STATE.md` — current contract plus clearly dated
   forensic context.
4. `docs/brain_v4/BRAIN4_INTERFACE.md` — ownership, entity and failure-mode
   contract.
5. `docs/brain_v4/OPERATING_RUNBOOK.md` and `HELPER_INVENTORY.md` — operating
   traps and machine-checked helper inventory.
6. Active implementation only: `config/packages/`, `config/scripts/`, and the
   live host. If these disagree with a document, the live host wins until the
   discrepancy is reconciled.

## Historical evidence — retain, do not use as a live snapshot

- Dated `step*`, `pending-improvements*`, and paired-carry design/review files
  record point-in-time decisions. Their title, status, and date define their
  scope; newer reviews may supersede their recommendation.
- `paired-carry-*` is offline design/replay work and is **not deployed** unless
  a current document explicitly says otherwise.
- `Ground-Up-Model/` is an archived offline model/replay tree from the original
  Brain4 shadow period. It is not a source of live configuration or a deployment
  target.
- `config/docs/session_logs/` is the chronological change record. It may report
  a transient condition or a then-current version; read its date before relying
  on it.
- `config/packages/_archive/` and files named `.bak*` or `pre_*` are rollback
  evidence. They are not loaded configuration and must not be bulk-edited.

## Reading rule

When a historical document conflicts with a current document, preserve the
historical statement and add/update a dated current-status note instead. For a
live decision, verify the relevant entity, active package, and physical writer
set rather than resolving the conflict by assumption.
