# Adversarial PR usage-ledger offline foundation

Timestamp: 2026-10-26 22:24:49 AEST
AI-WRITE-SYNC: sable-mint-arch-6842
Host/context: NUC development worktree `/tmp/ha-441-cExrz1`; Azure DevOps Work Item #441.
Scope: Offline journal validation and reviewed design only; no Home Assistant configuration, actuator, Azure role, immutability policy, or model change.

## Actions performed

- Observed prior AI sync marker `cobalt-orchid-river-5729` in the latest applicable PR #28 session log and source commit, then selected a new unused marker.
- Read the #441 acceptance criteria and the approved live read-backs: private Australia East storage account/container; isolated, unassigned meter managed identity; no reviewer Blob Data role at the container or inherited scopes.
- Added a bounded, hash-chained monthly JSONL parser with strict event types, UTC month/timestamp, unique reservations, role binding, and conservative full-reservation debit. Its output explicitly does not authenticate the Azure journal or authorise inference.
- Added offline tests for valid two-role records, tampering, duplicate/unknown records, wrong month/time, over-reservation usage, malformed bytes, and false authority claims.
- Documented the required authenticated, conditional-append runtime, least-privilege role tests, A$3/request and A$6 pilot caps, and Rich's 90-day retention choice. No retention policy was applied or locked.

## Files touched

Local: `agent_workflow/tools/adversarial_usage_ledger.py`, `agent_workflow/tests/test_adversarial_usage_ledger.py`, `agent_workflow/SHA256SUMS.txt`, `docs/devops/adversarial-pr-usage-ledger.md`, `docs/devops/adversarial-pr-review-gate.md`, and this log.
Remote: `/config/docs/session_logs/20261026_222449_aest__session_log__adversarial_usage_ledger.md` only.

## Validation evidence

- `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=agent_workflow/tools python3 -m unittest discover -s agent_workflow/tests -p 'test_*.py' -q`: 215 tests, OK, one skipped.
- `fw_core.integrity("agent_workflow")`: 158 package files verified; none missing, changed, or unexpected.
- `git diff --check`: no whitespace errors.
- This session log is a repository change record; mirroring to the remote log path and read-back are required before handoff.

Outcome: **PASS_WITH_NOTES** — offline validation only. The live trusted writer, immutable append path, atomic admission, metering provenance, model-bound runtime and reviewer/approver pilot remain incomplete.

Next actions: independently review this candidate; implement and test the Azure writer and read-only reviewer access; review then apply the 90-day protected-append policy; run bounded manual pilot only after authenticated reservation evidence; retain existing human and validate-only gates.
