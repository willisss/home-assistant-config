# Session log — NUC checkout ADO workflow guidance

- **Timestamp:** 2026-10-25 07:58:52 AEST
- **AI-WRITE-SYNC:** silver-egret-harbor-8042
- **Host/context:** `nuc-dev`, legacy GitHub-connected Home Assistant checkout; Azure Boards Task #379.
- **Scope:** Correct this checkout's `AGENTS.md` after Rich designated Azure Repos as the working area, live HA as operational truth, and GitHub as backup.

## Actions

1. Read the local write and session-log protocols and the ADO `AGENTS.md` and agent operating contract.
2. Replaced the obsolete NUC-authoritative and direct GitHub `origin/main` instructions with transition guidance for the legacy checkout.
3. Preserved the pre-existing dirty worktree and made no HA configuration or physical-device change.

## Files touched

- Local: `AGENTS.md` and this session log.
- Live log mirror: `/config/docs/session_logs/20261025_075852_aest__session_log__nuc_ado_workflow_guidance.md`.

## Validation and outcome

**PASS_WITH_NOTES.** The `AGENTS.md` diff was scoped and passed `git diff --check`. The log was mirrored to live `/config` and read back for a hash check. The local GitHub `origin` remains configured pending the controlled migration; no repository or HA runtime deployment occurred.

## Next actions

Complete Task #379's allowlisted import and drift decisions, then carry reviewed governance changes into ADO through its branch and PR process. Establish a separate one-way GitHub backup after the ADO baseline is settled.
