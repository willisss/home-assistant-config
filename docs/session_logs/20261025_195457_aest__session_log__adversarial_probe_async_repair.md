# Adversarial identity probe — asynchronous create repair

Timestamp: 2026-10-25 19:54:57 AEST
AI-WRITE-SYNC: copper-moon-harbor-2716
Host/context: NUC ADO PR #28 worktree; Rich operated authenticated Azure Cloud Shell for Azure observations and cleanup.
Scope: Azure Boards #436 under Feature #434; isolated safety and intent reviewer identity probes only. No model, Home Assistant actuator, required PR policy, or reviewer execution.

## Actions performed

- Rich's first `--create` run submitted the safety Container Apps job. The immediate CLI readback showed `Failed` and `Schedule`, while the ARM activity log showed its write was `Started` then `Accepted`, without a terminal success. The execution-history endpoint returned HTTP 500. The intent job was not submitted.
- Rich deleted the unintended safety job; Azure logged the write as `Canceled`, and the resource-group job inventory returned `[]`. This does not establish whether an execution occurred; no execution was intentionally started.
- Replaced the two-job create loop with a one-role `--submit-role` path. Submission is explicitly asynchronous and never reported as completed provisioning. A safety job must later be `Succeeded` and match the complete manual-only reviewed configuration before an intent submission is allowed. Plan files are commit-qualified so the previous Cloud Shell files cannot be silently reused after a PR source update.
- Updated the runbook with the incident, one-role sequence, and mandatory provisioning checks.

## Files touched

- Local repo: `agent_workflow/tools/prepare_adversarial_identity_jobs.py`, `agent_workflow/tests/test_prepare_adversarial_identity_jobs.py`, `docs/devops/adversarial-identity-probe-runbook.md`, and this session log.
- Remote live mirror: `/config/docs/session_logs/20261025_195457_aest__session_log__adversarial_probe_async_repair.md` only.
- Azure: the temporary failed safety job was removed by Rich; the final job inventory was empty. No intent job existed.

## Validation evidence

- Cloud Shell inventory after deletion: `[]`.
- ARM activity for the safety job write: `Started` and `Accepted` at approximately 19:08 AEST, then `Canceled` at approximately 19:24 AEST after deletion. No terminal successful create was shown.
- Local focused planner tests: 4 passed.
- Full `agent_workflow/tests` suite: 180 tests, 1 skipped, all remaining passed.
- `git diff --check` passed. No Azure job was created or started from the NUC.

Outcome: PASS_WITH_NOTES — the local fail-closed planner and runbook are repaired; Azure provisioning and runtime identity proof remain unverified.

Next actions: use the new full PR #28 source commit to download and preview the planner in Cloud Shell; submit safety only, await `Succeeded` and `Manual`, then submit intent after exact safety verification. Start neither until both stored plans and job histories are checked. Record the resulting runtime and ADO status evidence in #436 without shifting the probe-bound PR source commit mid-test.
