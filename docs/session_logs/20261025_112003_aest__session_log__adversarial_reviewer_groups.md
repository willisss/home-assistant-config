# Session log — adversarial reviewer Azure DevOps groups

- **Timestamp:** 2026-10-25 11:20:03 AEST
- **AI-WRITE-SYNC:** `copper-sparrow-bridge-7643`
- **Host/context:** NUC intended-state worktree for PR #28, separate from the Protect worktree; Azure DevOps organization `willisss`, Home Assistant project.
- **Scope:** Story #436 under Feature #434; complete and verify the Azure DevOps reviewer group separation checkpoint.

## Actions and evidence

1. Read-only Azure DevOps audit confirmed `ha-pr-safety-prosecutor` and `ha-pr-intent-advocate` are separate enrolled service principals, each with Basic access and Project Reader. Each principal's direct repository ACL allows only `GenericRead` and `PullRequestContribute`; the other Git permission actions are explicitly denied. The security ACL requires the legacy identity descriptor rather than the Graph descriptor.
2. Created project-scoped groups `HA PR Safety Reviewer` and `HA PR Intent Reviewer`. Added only the matching service principal to each group. No reviewer was added to the other's group, a human-reviewer group, or a policy-bypass group.
3. The immediate membership response after creation did not show the new membership. A separate follow-up Graph readback showed exactly one matching member in each group and the corresponding upward group membership on each principal, with no cross-membership.
4. Did not change branch policies, reviewer votes, PR status, Git content permissions, Azure resource roles, Container Apps jobs, Home Assistant configuration, or credentials. No model request was made.
5. Rich chose Azure Cloud Shell for the next Azure runtime check. No Azure CLI was installed on this NUC. The latest Azure management checkpoint remains 2026-10-12 and must be refreshed before runtime actions.

## Files touched

- Local intended-state files: `docs/devops/adversarial-pr-review-gate.md` and this session log on PR #28's source branch.
- Live mirror target: `/config/docs/session_logs/20261025_112003_aest__session_log__adversarial_reviewer_groups.md` only.

## Validation and outcome

- **Outcome:** PASS_WITH_NOTES. Azure DevOps group membership and direct least-privilege ACLs are verified, but Story #436 is not complete. No federated token, attributable PR read/status publication from either isolated Azure runtime, or emergency-disable exercise has yet been recorded.
- **Next actions:** In Azure Cloud Shell, recheck the two identities, federated credentials, matching AI resource roles, Container Apps environments and empty job inventory. Then use reviewed, immutable, manual-only jobs to test each runtime's own Azure DevOps read and external-status publication; record exact principal, commit, audience, execution and rollback evidence in #436. Keep model invocation gated by #441 budget admission and leave required status policies off until #440 rehearsals pass.
