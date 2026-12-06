# ADO PR-author identity bootstrap checkpoint

Timestamp: 2026-10-26 07:44:24 AEST  
Host/context: NUC development host and Rich's Azure Cloud Shell.  
Scope: Separate Codex PR-author service principal; not the two reviewer principals.

## Actions performed

- Verified the host lacks Azure CLI and has no active local Azure sign-in; Rich performed the tenant-checked Entra application creation in Cloud Shell.
- Rich created app `ha-codex-pr-author-20261026`: client ID `f13acf07-b5c6-4de3-80cf-383d64886ca5`, app object ID `45ec075f-cc1b-439d-b037-2742c3187aef`.
- Generated a 3072-bit RSA key and 90-day public X.509 certificate for host-side client authentication. Private key permissions are `600` in a `700` directory. Certificate SHA-256 fingerprint is `79:35:36:08:F3:69:C3:8E:28:BD:91:05:81:55:3F:19:D7:F9:8D:41:01:C8:22:A9:CE:BA:C2:1B:F1:09:2A:0C`; certificate expiry is 2027-01-24 07:37 AEST.
- Installed `msal==1.39.0` in an isolated per-identity virtual environment and created a host-side helper that requests an in-memory Azure DevOps token without printing it. The helper has not been used to request a token because the public certificate is not yet registered in Entra.
- Read the ADO Git permission namespace and existing policy. Planned only Read, Contribute, Create branch, and Contribute to pull requests on the Home Assistant repo, with all other Git bits denied and no Azure role or reviewer-group membership.
- Requested Rich's decision before assigning Basic ADO access if it would consume a paid seat.

## Files touched

Local only: `/home/rich/.config/ado-pr-author/private-key.pem` (secret; never mirrored), `/home/rich/.config/ado-pr-author/public-cert.pem`, `/home/rich/.config/ado-pr-author/ado_identity.py`, and isolated `.venv/`. No repository file changed.  
Remote: this session log at `/config/docs/session_logs/20261026_074424_aest__session_log__ado_pr_author_bootstrap.md` only.

## Validation evidence

- Private key and certificate public-key hashes matched.
- Certificate has `CA:FALSE` and digital-signature key usage; directory/key modes are `700`/`600`.
- Helper syntax parsed and pinned MSAL version reported `1.39.0`.
- ADO PR #28 remains authored by Richard Willis; no new PR-author service principal has been enrolled in ADO.
- Exact new remote session-log path was absent before creation.

Outcome: **PASS_WITH_NOTES** — local credential preparation and Entra app creation succeeded; Entra service-principal object, certificate registration, Basic entitlement approval, ADO ACL, attributable token test, and agent-authored rehearsal PR remain pending.

Next actions: Rich uploads only the public certificate to Cloud Shell, creates the Enterprise application object, registers that certificate, returns the service-principal object ID, and answers the Basic-seat decision. Then verify token identity, add least-privilege ADO access, and create a distinct-author rehearsal PR for human approval.
