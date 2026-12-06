# Session log — dedicated Azure DevOps PR-author identity

AI-WRITE-SYNC: cedar-ibis-vertex-6812

- Timestamp: 2026-10-26 14:04 AEST
- Host/context: NUC Codex host; Azure DevOps `willisss` / `Home Assistant`
- Scope: Work item #436; certificate-backed, non-human PR author for a separate approval rehearsal
- Outcome: PASS_WITH_NOTES — identity and scoped permissions verified; human approval and AI reviewer execution remain separate tests

## Actions

- Rich created the Entra application `ha-codex-pr-author-20261026` (application ID `f13acf07-b5c6-4de3-80cf-383d64886ca5`) and its service principal (object ID `e915451e-8982-46a6-af02-3bfb52c75f91`).
- A 3072-bit RSA public X.509 certificate was attached to work item #436 and registered on the application. Public PEM SHA-256: `d69becb62bd0b10a9b075cc9e594a859a10ee2953db2e87f52ceb15585bad267`. It expires 2027-01-23 21:37:34 UTC. The private key remained on the NUC in a restricted local directory and was not attached, uploaded to ADO, or committed.
- The NUC obtained an in-memory Entra token for the Azure DevOps resource. Before organization admission, ADO returned `TF401444`. ADO had one unused Basic seat within its five included seats; the principal was assigned that seat and `Home Assistant` project Reader access. Its ADO identity is `3da07b1c-193a-6007-a9b0-204cafd33278`.
- On the Home Assistant repository only, direct Git rights allow Read, Create branch and Contribute to pull requests (mask `16402`). Direct denies cover Administer, Force push, policy exemption, Edit policies, Manage permissions and Pull-request policy bypass (mask `43145`). Repository-wide Contribute was not granted. The `main` branch additionally denies direct Contribute (mask `4`).

## Files touched

- Live: `/config/docs/session_logs/20261026_140412_aest__session_log__ado_pr_author_identity.md`
- Reviewable mirror: `config/docs/session_logs/20261026_140412_aest__session_log__ado_pr_author_identity.md`
- No Home Assistant configuration, device, automation or actuator was changed.

## Validation and recovery

- Certificate registration and NUC certificate-based ADO sign-in succeeded. The token and private key were not printed or persisted in logs.
- ADO entitlement readback showed Basic active and direct membership in Home Assistant Project Readers. Project and repository reads under the service principal returned HTTP 200; entitlement administration under that principal returned HTTP 403 as expected.
- Initial Git ACL write failed because a Graph descriptor was not the legacy security descriptor required by ADO's Security API. The Identities API supplied the canonical `AadServicePrincipal` descriptor; the scoped repository ACL then persisted. A branch ACL read initially used a trailing slash; readback using ADO's canonical `main` token confirmed the direct deny.
- Final ACL readback: repository allow `16402`, deny `43145`, effective allow `81938`, effective deny `43145`; `main` direct deny `4`, effective deny `43149`.
- A separate PR from this principal is the next test. Its creation, human approval, AI reviewer inference and merge are **not** implied by this log.

## Next actions

1. Open an agent-authored PR linked to #436 for Rich to review; do not auto-complete it.
2. Verify the PR creator is the dedicated service principal and Rich's vote counts independently.
3. Test the AI reviewers under their separate identities and bounded model budget; the HA-access boundary was explicitly deferred by Rich for this pilot.
4. Rotate the certificate before expiry and recheck ADO permissions and seat allocation.
