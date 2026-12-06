# Adversarial identity probe — safety audience diagnostic preparation

Timestamp: 2026-10-25 20:57:23 AEST
AI-WRITE-SYNC: saffron-pine-orbit-6428
Host/context: NUC ADO PR #28 worktree; Rich operated authenticated Azure Cloud Shell for the one safety execution and its logs.
Scope: Azure Boards #436 under Feature #434; diagnostic-only follow-up to a failed safety identity probe. No model, Home Assistant actuator, required PR policy, Azure job update, or new execution in this write transaction.

## Actions performed

- Confirmed both Azure jobs were `Succeeded` and `Manual` before execution. Rich started exactly one safety execution, `ha-pr-safety-id-probe-ojyq88n`; it failed with `managed identity audience mismatch` after logging expected PR source commit `e6def49dde87f490ab9224eb3be7e048ec26c3aa`. The code path failed before federation or any ADO request/status post. The intent job remains unstarted.
- Read #436 and the repository/remote handoff protocols. Observed the previous marker `copper-moon-harbor-2716` in the latest commit and matching local/remote session log; selected this transaction's unused marker.
- Added a standalone diagnostic that calls only the Container Apps local identity endpoint and emits bounded audience/resource values, endpoint-query Booleans, and tenant/principal-match Booleans. It cannot call ADO and never prints a token, assertion, identity header, or endpoint URL.
- Added an offline planner that verifies the exact original safety plan and both source hashes, then writes a one-container Jobs Start override body for the existing safety job. It cannot submit or start anything, and it leaves both stored jobs unchanged.
- Documented the failed execution, diagnostic review gate, and the fact that a later PR source commit makes the original jobs' `EXPECTED_COMMIT` stale for normal probing.

## Files touched

- Local repo: `agent_workflow/tools/adversarial_identity_audience_diagnostic.py`, `agent_workflow/tools/prepare_adversarial_audience_diagnostic.py`, both matching offline test files, `docs/devops/adversarial-identity-probe-runbook.md`, and this session log.
- Remote live mirror: `/config/docs/session_logs/20261025_205723_aest__session_log__adversarial_audience_diagnostic_prep.md` only, after local validation.
- Azure: no resource write or execution in this transaction. The previous safety execution's log is diagnostic evidence, not a request to rerun it. Intent remains idle.

## Validation evidence

- Diagnostic source SHA-256: `0bf66dfdfa0c46d09923a648e3ef100322b58282edb8ee52fd51c2ef90a9fc66`.
- Offline diagnostic tests verify no token/header output, rejection of remote endpoints, bounded claim output, exact old-plan matching, one diagnostic-only container, and rejection of changed plans or unreviewed source.
- Full `agent_workflow/tests` suite: 188 tests run, one skipped, all remaining passed with bytecode creation disabled. The first full run failed only because the source-text convention test scanned generated `.pyc` caches; those 25 generated cache files were removed and the same suite passed.
- `git diff --check` passed. A first remote read attempt used the wrong SSH identity; a retry with the dedicated HA key reached the host. BusyBox `find` lacked `-printf`; a read-only `ls` retry confirmed the latest remote log matched the observed marker.

Outcome: PASS_WITH_NOTES — a reviewed diagnostic-only execution body can be prepared, but no additional Azure execution has occurred and the actual token audience remains unknown.

Next actions: deliver this change to PR #28 for Rich's review. In Cloud Shell, download the exact reviewed diagnostic files, verify SHA-256, and generate/inspect the local Jobs Start body. Recheck both stored jobs and execution histories. Only then submit the one additionally approved safety diagnostic execution; inspect its sanitized log before deciding on any federation repair or normal probe rerun. The intent job must remain unstarted.
