# Story #437 — offline adversarial report contract

Timestamp: 2026-10-26 07:18:33 AEST
AI-WRITE-SYNC: lumen-harbor-maple-4827
Host/context: NUC PR #28 worktree; Azure DevOps Story #437 under Feature #434.
Scope: Prepare only the offline immutable-manifest, first-pass report, and rebuttal evidence contract. No reviewer execution, model inference, Home Assistant request, Azure job start, required branch policy, or live configuration change.

## Actions performed

- Read the repo operating contract, AI write-sync and session-log protocols, and Home Assistant safety entry point. Confirmed the worktree was clean and the latest local/live log carried `ember-quartz-meadow-7346`.
- Recorded Rich's acceptance of the residual project-wide Readers inheritance on Story #436 as comment 8746946. No ADO group membership or permission changed; the separate no-HA-reachability criterion remains open.
- Added a pure offline Story #437 evidence module. It hashes a caller-supplied exact-commit manifest, checks first-pass report bindings and cited source line ranges, rejects uncited findings and material findings paired with approval, seals both first passes, and only then constructs rebuttal packets. It explicitly cannot authenticate ADO evidence, principal authorship, independent storage, or pre-commit nondisclosure.
- Added eight focused tests and documented this candidate's limits in the adversarial gate contract. Updated the package checksum inventory.

## Files touched

- Local repo: `agent_workflow/tools/adversarial_evidence.py`, `agent_workflow/tests/test_adversarial_evidence.py`, `agent_workflow/SHA256SUMS.txt`, `docs/devops/adversarial-pr-review-gate.md`, and this log.
- Live mirror target: `/config/docs/session_logs/20261026_071833_aest__session_log__adversarial_report_contract.md` only.
- Azure/ADO: one Story #436 comment; no PR status, policy, identity, job, or model change.

## Validation evidence

- Baseline focused adversarial suite before edits: 20 tests passed.
- New focused evidence suite: 8 tests passed.
- Full offline package suite after edits: 203 tests, 202 passed, 1 skipped, no failures/errors. The test runner's `planned`/`submitted` console lines are mocked fixtures, not Azure submissions.
- Package integrity: 156 files verified, no missing/changed/unexpected files. `git diff --check` passed.
- First live SSH attempt used the IP directly and lacked the configured key; retry with the `ha` alias succeeded. An initial remote `find -printf` check failed because BusyBox does not support that flag; `sudo ls` and a direct read of the latest log succeeded. No remote file was altered by those checks.

Outcome: PASS_WITH_NOTES — an offline evidence contract exists, but Story #437 is not implemented or activated. The next PR source commit will make prior exact-commit identity-probe statuses stale.

Next actions: Authenticate and freeze the ADO source snapshot; verify file bytes and diff against the manifest; build two isolated reviewer runtimes and separate first-pass stores with #441 budget admission; prove no HA reachability; then test attribution, rebuttal, stale-commit invalidation, and failure cases before any blocking status policy.
