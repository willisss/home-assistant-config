# Session log — scripts and Alarmo source baseline candidate

- **Timestamp (AEST):** 2026-09-19 20:58:03
- **Host/context:** Azure Repos branch `task-383-scripts-alarmo-baseline`, based on reviewed `azure/main` at `37801d8640930610b4f8972fcd58a85bba7e9a95`
- **Work Item:** Azure Boards Task #383 — Create review-only import of scripts and Alarmo source baseline
- **AI-WRITE-SYNC:** marmot-azalea-cairn-1486

## Scope

Create a review-only candidate containing exactly `config/scripts.yaml`, the two
specified Alarmo packages, and `docs/alarmo-behaviour.md`. This transaction does
not deploy, reload, restart, or otherwise alter Home Assistant.

## Actions performed

1. Observed the preceding marker `juniper-ocelot-fresco-5913` and checked the
   `marmot-azalea-cairn` marker family before repository edits.
2. Completed the preceding read-only reconciliation and bounded sensitive-safe
   allowlist review (external records retained outside the repository).
3. Performed immediate live SHA-256 preflight before copying. All four path
   pairs matched: scripts `509cde57535df4f8a7c6289f18345883165adf2d218c0d32302e9d128a896f11`,
   Alarmo confidence `e190aba6b8f55542d921e85c937ad56dd535faef0711e8ed23162cdbfb212e3b`,
   Alarmo notification `a79bc5244c3666f1262d80f287460b784fa3856e6d2916d30b9e98e7bbe3df2f`,
   and documentation `c6477251621b225b737194a4f83fdfeb13065a0a37563e88705a4eaf75b32efa`.
4. Copied only those exact source files into the isolated worktree.

## Files touched

- `config/scripts.yaml`
- `config/packages/alarmo_presence_confidence.yaml`
- `config/packages/alarmo_trigger_notification.yaml`
- `docs/alarmo-behaviour.md`
- `config/docs/session_logs/20260919_205803_aest__session_log__scripts_alarmo_baseline.md`
- `/config/docs/session_logs/20260919_205803_aest__session_log__scripts_alarmo_baseline.md` — required mirror of this record

## Validation evidence

- The immediate live checksum preflight matched all four source paths.
- The constrained scan found no password, token, API-key, bearer, or
  client-secret pattern in these files. It is not a full sensitive-history
  clearance.
- The Alarmo review found automation and action declarations; the notification
  package has notification references. This PR imports reviewed source only;
  any live deployment still needs a separate safety review and approval.
- `git diff --cached --check` reports an inherited end-of-file whitespace warning
  in `config/scripts.yaml`. The exact verified source bytes are intentionally
  preserved.
- The first checksum command lacked `ssh` on its shell path and did not run.
  The one justified retry used `/usr/bin/ssh` and produced the recorded matches.

## Outcome

**PASS_WITH_NOTES** — candidate is ready for draft pull-request validation.
`configuration.yaml`, `automations.yaml`, and `presence_model.yaml` are not in
scope. No Home Assistant configuration changed.

## Next actions

Mirror and read back this log, validate staged scope and copied hashes, commit
with this marker, and open a draft PR for independent review. Keep Task #383
open until an explicit merge decision is made.
