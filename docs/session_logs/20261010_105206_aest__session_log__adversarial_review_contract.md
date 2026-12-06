# Session log — adversarial PR review contract and arbiter

- **Timestamp:** 2026-10-10 10:52 AEST
- **AI-WRITE-SYNC:** `saffron-quartz-vertex-6521`
- **Host/context:** Home Assistant intended-state workspace; Feature #434 / User Stories #435–#437 and Azure DevOps identity hardening.
- **Scope:** Define a fail-closed, offline arbiter contract and finish the minimum Azure DevOps entitlement/repository permissions for the two reviewer principals. No reviewer runtime, branch status policy, deployment, Home Assistant configuration, or physical action is enabled.

## Actions performed

- Upgraded `ha-pr-safety-prosecutor` and `ha-pr-intent-advocate` from Stakeholder to Basic, after Rich explicitly approved the two Basic assignments.
- Assigned each principal exactly two repository permissions: **Read** and **Contribute to pull requests**. Explicit deny is recorded for source contribution, force push, branch/tag creation, all bypasses, policy/permission administration, repository administration, advanced-security settings, and migration administration.
- Added `docs/devops/adversarial-pr-review-gate.md` as the canonical reviewer, evidence, human-approval, protected-path, rollout, audit, and emergency-disable contract.
- Added the offline `agent_workflow/tools/adversarial_gate.py` deterministic assessment and its test coverage. It requires the two exact role/principal bindings and exact PR/source-commit/snapshot bindings; missing, stale, duplicate, wrong-principal, material, or human-decision reports fail closed. It explicitly does not claim authentication, publish a status, or approve release.
- Published the scoped branch and opened PR #28, `Feature #434: independent adversarial PR review gate foundation`, linked to #434–#437. It targets `main`; no policy, deployment, or Home Assistant change was made.
- PR #28's first build (#82) correctly failed closed because the package integrity manifest reported the two new source files as unexpected. Added their exact hashes to `agent_workflow/SHA256SUMS.txt`, then reran validation; the updated source will be revalidated by the PR policy.
- The first repaired checksum ordering also failed the package's lexical-order guard. Reordered the two entries to the required exact path order; the integrity check now verifies all 142 files with no missing, changed, or unexpected path.
- The first ACL REST call failed because the Graph descriptor string was not the Security API's identity-descriptor shape. Recovered with the Azure DevOps security command, which resolved both principals and returned effective allow/deny bits.
- The first test invocation used unavailable `python`; reran with `python3`. A second invocation wrote reports under the macOS-linked default temporary root, which the package correctly rejects; reran under a direct `/private/tmp` directory.

## Files touched

- Local + remote mirror: `config/docs/session_logs/20261010_105206_aest__session_log__adversarial_review_contract.md`.
- Local repository candidate: `docs/devops/adversarial-pr-review-gate.md`.
- Local repository candidate: `agent_workflow/tools/adversarial_gate.py`.
- Local repository candidate: `agent_workflow/tests/test_adversarial_gate.py`.
- Local repository candidate: `agent_workflow/SHA256SUMS.txt`.

## Validation evidence

- Azure DevOps entitlement read-back reports Basic access and Project Readers membership for both principals.
- Repository ACL read-back reports effective allow bits `16386` (Read + PR contribution) and effective deny bits `1032189` for each principal.
- `python3 -B agent_workflow/tools/run_tests.py` completed 168 tests: 166 passed, 0 failed, 0 errors, 2 honest optional skips; source was unchanged during the run.
- `python3 -B agent_workflow/tools/ha_workflow.py integrity --root agent_workflow` verified 142 files with no missing, changed, or unexpected entry after the manifest repair.
- `python3 -m py_compile agent_workflow/tools/adversarial_gate.py` and `git diff --check` passed.

## Outcome

**PASS_WITH_NOTES.** Two separate, Basic Azure DevOps reviewer identities now have least-privilege repository access, and the candidate includes a deterministic fail-closed arbiter contract. The first PR build failed as designed on a missing integrity-manifest entry; its bounded repair is awaiting the replacement PR build. The identities have no usable credential yet: an actual independent OIDC runtime for each principal, authenticated status-author verification, a dedicated human-reviewer group, controlled rehearsals, and only then a blocking status policy remain required.

## Next actions

1. Provision two genuinely separate OIDC workload issuers/subjects and isolated reviewer execution/report stores; record the attested runtime details in #436.
2. Implement reviewer services against the immutable PR snapshot and authenticate their statuses as the exact Azure DevOps principals.
3. Create the human-reviewer group, exclude both bots, and rehearse #440 before enabling the arbiter status policy.
