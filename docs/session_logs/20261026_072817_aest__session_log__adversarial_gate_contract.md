# Adversarial gate contract integration

Timestamp: 2026-10-26 07:28:17 AEST  
AI-WRITE-SYNC: cobalt-orchid-river-5729  
Host/context: NUC development checkout `/tmp/ha-436-ihnbHq`; Azure DevOps PR #28 branch.  
Scope: Offline Story #437 report-to-arbiter contract; no live Home Assistant configuration or actuator change.

## Actions performed

- Checked a clean worktree and observed the previous sync marker `lumen-harbor-maple-4827` in the latest commit.
- Found that the legacy arbiter expected a single `line` citation while the sealed evidence contract requires `start_line` and `end_line`.
- Added a strict offline `assess_sealed` path and made the CLI use a manifest plus two sealed first-pass reports. It validates the complete evidence contract, distinct assigned principals, report hashes, source bindings, and cited material findings. The sparse-report function remains legacy test support and is explicitly excluded from runtime-gate use.
- Added regression cases for two approvals, cited high finding, human decision, tampering, sparse report, stale source, duplicate role, and invalid principal/policy.
- Updated the design document and package checksum inventory.
- Confirmed Rich approved only a bounded model pilot after trusted metering and no-HA-reachability checks; the HA boundary decision remains TBD. No model call, new reviewer job, policy activation, or PR vote occurred.

## Files touched

Local: `agent_workflow/tools/adversarial_gate.py`, `agent_workflow/tests/test_adversarial_gate.py`, `agent_workflow/SHA256SUMS.txt`, `docs/devops/adversarial-pr-review-gate.md`, and this log.  
Remote: `/config/docs/session_logs/20261026_072817_aest__session_log__adversarial_gate_contract.md` only.

## Validation evidence

- `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=agent_workflow/tools python3 -m unittest discover -s agent_workflow/tests -p 'test_*.py' -q`: 207 tests, OK, one skipped.
- `fw_core.integrity("agent_workflow")`: verified 156 package files; no missing, changed, or unexpected files.
- `git diff --check`: no whitespace errors.
- The new session-log target did not exist on the HA host before mirroring.

Outcome: **PASS_WITH_NOTES** — offline contract mismatch fixed; live reviewer execution, trusted ledger, HA boundary, authenticated report provenance, and distinct PR author/human approval rehearsal remain incomplete.

Next actions: verify distinct ADO author identity for a rehearsal PR; settle HA reachability boundary without disrupting app/integrations; build trusted metering and isolated reviewer runtime; run bounded manual rehearsals; verify an independent human approval before enabling any required status policy.
