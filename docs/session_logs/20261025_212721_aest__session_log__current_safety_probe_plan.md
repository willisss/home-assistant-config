# Story #436 — current-commit safety probe planning

Timestamp: 2026-10-25 21:27:21 AEST
AI-WRITE-SYNC: ember-quartz-meadow-7346
Host/context: NUC PR #28 worktree. Rich operates Azure Cloud Shell for Azure requests.
Scope: Prepare one current-commit normal safety probe execution after the successful audience-only diagnostic. Intent remains idle. No model, Home Assistant actuator, required PR policy, federation edit, stored Azure job update, or Azure execution in this write transaction.

## Actions performed

- Confirmed that both stored manual jobs still contain the old probe and old PR source commit; the prior safety normal execution failed at the local audience check, and the diagnostic-only safety execution observed the token-exchange v2 audience GUID with zero ADO requests.
- Added an offline planner that validates both exact historical job plans, their embedded old probe hash, the reviewed corrected probe hash, fixed single identities and environments, and a full new PR source commit. It emits one safety Jobs Start override body plus two current-commit replacement-job specifications for later review. It makes no Azure or ADO request.
- Added offline tests for exact one-container safety body, distinct manual-only later specs, rejection of modified historical plans/identities, stale commit, and wrong source.
- Updated the runbook with the staged safety-first execution boundary and explicit prohibition on starting the unmodified stored job or running intent before safety evidence is understood.

## Files touched

- Local repo: `agent_workflow/tools/prepare_adversarial_current_probe.py`, `agent_workflow/tests/test_prepare_adversarial_current_probe.py`, `agent_workflow/SHA256SUMS.txt`, `docs/devops/adversarial-identity-probe-runbook.md`, and this log.
- Live mirror target: `/config/docs/session_logs/20261025_212721_aest__session_log__current_safety_probe_plan.md` only.
- Azure/ADO/HA runtime: no mutation by this transaction.

## Validation evidence

- Focused offline planner tests: 4 passed.
- Package integrity: 154 files verified, no missing/changed/unexpected files.
- Full offline suite: 195 tests, 194 passed, 1 skipped, no failures/errors.
- `git diff --check` passed. The first SSH connectivity check used an incorrect target and was sandbox-blocked; live mirror uses the configured HA SSH target.

Outcome: PASS_WITH_NOTES — the current-commit safety execution is only planned, not run; federation, ADO permission, and status authorship remain unproven.

Next actions: review the pushed exact PR source commit and planner hashes; in Cloud Shell download those exact files, run the offline planner against the old plan files, inspect its output and live preflight, and submit only the safety Start override once. Inspect the new safety execution and independently verify any non-blocking status author before considering intent or stored job updates.
