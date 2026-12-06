# Session log — Protect credential-safe fetch candidate

- **Timestamp:** 2026-10-25 08:32:58 AEST
- **AI-WRITE-SYNC:** ember-heron-signal-7426
- **Host/context:** `nuc-dev`, ADO branch `work-item/452-protect-secret-safe-fetch`; Task #452 under open Story #321; HA Core at live `/config`.
- **Scope:** Prepare a reviewed, secret-free replacement for the Protect bootstrap fetch and a controlled rotation runbook. No credential rotation or live code deployment in this transaction.

## Actions and files touched

1. Confirmed Rich's approval to proceed; read the Task and open parent Story, agent contract, source/sync protocols, and applicable HA safety guidance.
2. Read-only live checks confirmed the old script hash `1f597feba65b776f4bf278e627dbda87829de47b72c9d4c2dcb247ec4d30b44e`, existing ignored `protect_user`/`protect_pass` keys matching the inline values, valid TLS to the Protect console, required tools in HA Core, and a persistent mode-644 cookie jar. No values were printed.
3. Created `config/scripts/protect_fetch_bootstrap.sh` as a secret-free candidate. It reads the existing ignored HA secret keys into a private temporary form file, uses a temporary cookie jar, validates TLS and HTTP status, and validates/stages bootstrap JSON before replacement. The existing jq mapping section was copied unchanged. No legacy credential-bearing blob or Git history was imported.
4. Added `docs/devops/protect-credential-cutover.md` with review, deployment, rotation, verification, rollback, and GitHub-history gates, plus this log at `config/docs/session_logs/20261025_083258_aest__session_log__protect_credential_safe_fetch.md`.
5. Mirrored this log only to live `/config/docs/session_logs/`. Azure Boards Task #452 was marked Active with non-secret preflight evidence. Live script, UniFi account, HA secrets, cookie jar, and HA runtime were not modified.

## Validation and outcome

**PASS_WITH_NOTES.** Local and HA Core `sh -n` checks passed; embedded Python parsed in both environments. The jq mapping tail is byte-for-byte unchanged from the live/legacy script. A memory-only comparison confirmed the old password is absent from the new source; TLS bypass flags are absent. Current bootstrap data satisfies the proposed camera-array validation. Functional login/fetch and rotation are pending reviewed deployment and an authenticated UniFi administrator action.

## Next actions

Open and independently review the scoped Task #452 PR. After reviewed merge and live-drift preflight, deploy and verify the script with the current ignored secret, then coordinate UniFi rotation and the HA secret update. Remove the old cookie jar only after verification. Separately remediate the exposed GitHub current file and assess its history; never import that history into ADO.
