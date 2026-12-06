# PR #28 managed-identity audience correction

Timestamp: 2026-10-25 21:20:27 AEST
AI-WRITE-SYNC: violet-cedar-lighthouse-5834
Host/context: NUC ADO PR #28 worktree; Rich supplied the Azure Cloud Shell execution result.
Scope: Azure Boards #436 under Feature #434. Correct the offline identity probe's narrow audience precheck after one approved safety diagnostic. No Home Assistant actuator, model, Azure job update, normal probe execution, intent execution, PR policy change, or status post in this write transaction.

## Actions performed

- Recorded safety diagnostic execution `ha-pr-safety-id-probe-lf2w55x` as `Succeeded`: it requested `api://AzureADTokenExchange`, observed v2.0 token audience `fb60f99c-7a34-4190-8149-302f77469936`, matching response resource, tenant, and safety principal, with zero ADO requests. The previous normal safety execution remains `Failed`; intent remains unstarted.
- Confirmed Microsoft documents v2.0 `aud` as the API client ID and identifies this exact GUID as the public AAD Token Exchange endpoint resource. The diagnostic does not prove federation or ADO access.
- Restricted the normal probe to accept only the exact token-exchange resource URI or this exact v2.0 GUID, with the requested response resource, tenant, and principal still checked. The reviewer-app/ADO audience check is unchanged.
- Pinned the corrected probe hash in the normal job planner. Kept the historical diagnostic reproducible by extracting and hash-checking the original probe source from the original plan and rebuilding with its original hash.
- Updated focused tests, the package checksum inventory, and the runbook. Both stored jobs still embed the earlier source and obsolete PR commit; they were not modified.

## Files touched

- Local repo: `agent_workflow/tools/adversarial_identity_probe.py`, `agent_workflow/tools/prepare_adversarial_identity_jobs.py`, `agent_workflow/tools/prepare_adversarial_audience_diagnostic.py`, their two affected test files, `agent_workflow/SHA256SUMS.txt`, `docs/devops/adversarial-identity-probe-runbook.md`, and this log.
- Remote live mirror: this session log only at `/config/docs/session_logs/20261025_212027_aest__session_log__pr28_token_audience_correction.md`.
- Azure: no resource write or execution in this transaction. Rich's preceding safety diagnostic execution is evidence, not authorisation to rerun either normal job.

## Validation evidence

- Corrected probe SHA-256: `00d3f2e3a055240a61b6a9a71421c48386dba8b404464e2d373844b9095ddd57`.
- Focused identity/provisioning/diagnostic tests: 14 passed.
- Historical replay recovered the original probe hash `3cb4d9ce945509d22d73601487de07ec9dbdf6925e5eb59a5e1f946161ff467b` and reproduced diagnostic body hash `9a7af2bd8496d84cb0cd28969a0416c3e3c627932a6ac2323f0ef0df2b91d25a`. The first replay attempt used placeholder resource IDs and was rejected as expected; the retry used the exact reviewed IDs and passed.
- Package integrity: `verified`, 152 files, no missing, changed, or unexpected files.
- Full offline runner: 191 tests, 190 passed, one skipped, zero failures/errors, exit code 0. `git diff --check` passed.

Outcome: PASS_WITH_NOTES — the reviewed offline code now recognizes the observed v2.0 audience, but no federation or ADO runtime proof has occurred.

Next actions: deliver this commit to PR #28 and verify its validation policy. Separately review exact-current-commit job replacement or bounded execution override, obtain approval for any further safety/intent execution, and preserve the FIC audience `api://AzureADTokenExchange` unless independent evidence requires a change.
