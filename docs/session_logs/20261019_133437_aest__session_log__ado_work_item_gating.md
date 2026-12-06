# Session log — Azure Boards work-item gating

- Timestamp: 2026-10-19 13:34:37 AEST
- AI-WRITE-SYNC: river-lantern-cobble-1842
- Host/context: local repository `/Users/rich/HomeAssistant`; Azure Boards project `Home Assistant`
- Scope: establish the default Azure Boards work-item gate and define material work in the agent instructions.

## Actions performed

1. Reviewed the agent contract, change-control guidance, Azure Boards hierarchy guidance, current worktree status, and prior AI write-sync handoff.
2. Created Azure Boards Task 447, `Strengthen agent instructions for Azure Boards work-item gating`.
3. Created scoped branch `work-item/447-ado-work-item-gating`.
4. Updated `AGENTS.md` to require identifying or creating the smallest appropriate Azure Boards Work Item before material work, define material work and narrow exemptions, and direct a safe pause when hierarchy is unclear.

## Files touched

- Local: `AGENTS.md`
- Local and remote mirror target: `config/docs/session_logs/20261019_133437_aest__session_log__ado_work_item_gating.md` and `/config/docs/session_logs/20261019_133437_aest__session_log__ado_work_item_gating.md`

## Validation evidence

- Task 447 was created as an Azure Boards Task, the smallest appropriate hierarchy for independently verifiable documentation and operating-record work.
- The new marker family `river-lantern-cobble` was absent from the repository worktree and commit history before writing.
- Pending: review the patch and verify the mirrored remote session log after upload.

## Outcome

PASS_WITH_NOTES — repository instruction update is complete locally; remote session-log mirroring and final validation remain.

## Next actions

1. Review the scoped diff.
2. Mirror this session log to live `/config/docs/session_logs/` and verify it is readable.
3. Commit only `AGENTS.md` and this session log with `AI-WRITE-SYNC: river-lantern-cobble-1842`.
