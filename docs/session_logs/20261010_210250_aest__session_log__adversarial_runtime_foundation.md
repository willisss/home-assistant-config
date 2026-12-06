# Session log — adversarial reviewer runtime foundation

- **Timestamp:** 2026-10-10 21:02:50 AEST
- **AI-WRITE-SYNC:** `ember-canyon-pulse-7045`
- **Host/context:** intended-state worktree `/private/tmp/ha-ado-434`, branch `work-item/434-adversarial-pr-review-gate-impl`; Azure subscription `Visual Studio Enterprise`.
- **Scope:** Feature #434 / Stories #436, #437, and #441 — provision the independently attributable Azure AI and workload-identity foundation under the approved A$25 gate envelope.

## Actions and evidence

1. Confirmed Australia East as the deployment location. A regional Standard model deployment had zero subscription quota, while Global Standard had 5,000 available units. Global Standard may process inference outside Australia; no prompts or completions were sent.
2. Created resource group `rg-ha-adversarial-pr-au`, tagged with owner, workload, and the A$25 envelope.
3. Created two separate Australia East AI Services resources: `ha-pr-safety-review-au` and `ha-pr-intent-review-au`. Each has a separate `gpt-4.1-mini` (`2025-04-14`) Global Standard deployment at 10K TPM: `safety-reviewer` and `intent-reviewer`.
4. Created two separate user-assigned managed identities: `ha-pr-safety-runtime-mi` and `ha-pr-intent-runtime-mi`. Each has exactly the `Cognitive Services OpenAI User` role on its matching AI resource and no role on the other.
5. Added one federated credential to each existing Azure DevOps reviewer application. The trust binds only its matching managed-identity principal, the tenant issuer, and audience `api://AzureADTokenExchange`. No secret, certificate, PAT, Azure AI key, service connection, or Home Assistant credential was created.
6. Registered the `Microsoft.App` provider and created two separate Australia East Container Apps environments, each with a separate generated Log Analytics workspace. Azure reports both environments as `Waiting`; a manual-only job create was rejected with `ManagedEnvironmentNotProvisioned`. No job exists and no execution occurred.
7. Verified the two AI resources, model deployments, managed identities, resource-scoped role assignments, federated credentials, and the `Waiting` environment state. The existing PR #28 offline validation remains approved.

## Files touched

- Local intended-state files: `docs/devops/adversarial-pr-review-gate.md` and this session log.
- Live mirror target: `/config/docs/session_logs/20261010_210250_aest__session_log__adversarial_runtime_foundation.md` only.

## Recovery notes

- The initial Container Apps provider registration delayed environment creation; provider state is now `Registered`.
- One role-assignment loop did not split paired shell values under zsh and was rejected before it assigned a role. The two role assignments were then created explicitly and verified.
- A job command with `-c` was rejected by the Azure CLI argument parser before resource creation. A retry with `/bin/false` was rejected because the environment is not provisioned. Neither attempt created a job or ran a container.
- An unreferenced, generated Log Analytics workspace was present after the provider-registration retry. Its customer ID did not match either environment's configured workspace, no data was written to it, and it was soft-deleted after the final association audit. Azure retains it recoverably for 14 days; the two environment-linked workspaces remain.

## Outcome and next actions

- **Outcome:** PASS_WITH_NOTES. The model and identity foundation is deployed and independently scoped; the reviewer execution layer remains deliberately inactive because Azure has not completed the Container Apps environments.
- When both environments report `Succeeded`, create manual-only jobs with the matching managed identity, deploy the reviewed runner image, complete the Azure DevOps least-privilege read/status test, and perform Story #440 controlled PR rehearsals. Do not enable an external status policy before those rehearsals pass.
