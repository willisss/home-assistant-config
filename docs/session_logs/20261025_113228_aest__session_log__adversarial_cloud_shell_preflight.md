# Session log — adversarial reviewer Cloud Shell preflight

- **Timestamp:** 2026-10-25 11:32:28 AEST
- **AI-WRITE-SYNC:** `silver-kite-orchard-5382`
- **Host/context:** NUC intended-state worktree for PR #28; Rich ran read-only Azure CLI commands in PowerShell Azure Cloud Shell and supplied their output in the conversation.
- **Scope:** Story #436 under Feature #434; verify the Azure configuration checkpoint before any reviewer runtime test.

## Actions and validation evidence

1. Rich confirmed the selected Azure subscription is `Visual Studio Enterprise` and both `ha-pr-safety-env-au` and `ha-pr-intent-env-au` report `Succeeded`. `az containerapp job list` returned `[]`.
2. The two user-assigned managed identities resolved to distinct principal IDs: safety `fcedc9a6-8111-4cb1-a5c9-7d8ead096507`; intent `1ac8b60d-e298-4ed0-873c-fc70e6252c31`.
3. The two reviewer app registrations resolved separately: safety `b22dc984-72bc-4785-8197-1c1ef23ad919`; intent `bcbcea29-40f6-4b22-8eb2-63f645a384cd`.
4. Each app's federated-credential list returned one entry. Both use issuer `https://login.microsoftonline.com/9a1fd915-b3c7-4b16-9675-0d26206f67b3/v2.0` and audience `api://AzureADTokenExchange`; the safety credential's subject matches only the safety managed-identity principal, and the intent credential's subject matches only the intent principal.
5. `az role assignment list --assignee-object-id ... --all` returned one direct `Cognitive Services OpenAI User` assignment for each managed identity, scoped to `ha-pr-safety-review-au` and `ha-pr-intent-review-au` respectively. This command did not test inherited/group permissions.
6. The first pair of environment queries failed because the PowerShell paste split the commands after `--query`; Rich reran each as a complete one-line command and both returned `Succeeded`. No Azure mutation occurred.
7. No job, image, execution, workload token, Azure DevOps PR read/status, model inference, required status policy, or Home Assistant change was created or performed in this session.

## Files touched

- Local intended-state files: `docs/devops/adversarial-pr-review-gate.md` and this session log on PR #28's source branch.
- Live mirror target: `/config/docs/session_logs/20261025_113228_aest__session_log__adversarial_cloud_shell_preflight.md` only.

## Outcome and next actions

- **Outcome:** PASS_WITH_NOTES. The visible Azure configuration matches the intended separated trust and direct resource scopes; Story #436 remains open because neither runtime has proved a federated Azure DevOps read/status operation.
- Before a runtime test, verify the selected tenant and effective permissions, review an immutable probe image and job definition, and agree the scope of two manual-only executions and non-blocking test statuses. Record the actual authenticated principal, PR/source commit, token audience (not token value), execution/log identity, retention and emergency-disable operator in #436. Do not invoke a model or enable a required status policy as part of this identity test.
