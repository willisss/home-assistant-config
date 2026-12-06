# Session log: Step 6a scope-audit response re-review

**AI-WRITE-SYNC:** `indigo-wallaby-cirrus-9062`

**Observed predecessor marker:** `basalt-riverstone-ember-4471`

**When:** 2026-07-31 19:39 AEST

**Host/context:** `~/HomeAssistant`, live HA `/config`, Core container and
Recorder MariaDB

**Scope:** detailed read-only Brain4 review plus documentation. No helper,
entity, automation, actuator or work-mode state changed.

## Outcome

**FAIL** for pricing-only promotion closure. The current live v3 path and inert
Step 6a shadows are safe. Whole-path Step 6a remains `NO-GO`.

Commit `d04683f` fixes the predecessor review's three exact scope attacks and
corrects the cutover plan to two files and three strictly Boolean-gated
consumers. A new adversarial case still false-passes: the audit parses
`configuration.yaml` for include paths but never scans the file itself, so a
valid inline `rest_command` consumer of
`sensor.brain4_replacement_v4_shadow` receives `PASS`.

The reported 60 active surfaces are 60 list entries but only 32 unique files;
all 28 package files are appended twice.

## Actions and evidence

1. Verified commit `d04683f` and the newest live session log both carried
   `basalt-riverstone-ember-4471` before any repository write.
2. Inspected the commit diff, guard, 13-case fault harness, regression wrapper,
   candidate package and cutover design.
3. Ran local and live `/config` regression wrappers:
   - 139 engine/surface tests passed;
   - scope audit reported pass;
   - 13 committed scope fault tests passed;
   - documentation audit passed.
4. Added a valid inline `rest_command` reference to an isolated config copy.
   The audit still returned `PASS`.
5. Inspected discovery paths directly: 60 listed, 32 unique, 28 duplicates.
6. Verified the strict Jinja gate live:
   - Boolean `True` -> gate open;
   - missing attribute `None` -> gate closed.
7. Reran the full-July read-only Recorder replay:
   - 1,470 samples, zero coverage failures;
   - 1,052 current-interval refills;
   - 18 whole-path bridge-status changes;
   - 27 observed `BRIDGE_SHORT` Force Charge samples;
   - one lost recovery request, the existing 2026-07-17 13:01 counterexample;
   - no arbitrage-buy or EV-protect changes.
8. Checked live health:
   - Core 2026.7.3, Supervisor 2026.07.5, HAOS 18.1 healthy/supported;
   - configuration valid; no repairs, including dismissed;
   - armed on, override Auto, shadow mode off, data fresh;
   - decision Self Use and FoxESS work mode Self Use;
   - latest apply trace was a normal already-correct no-op;
   - v3, Jinja and Python replacement prices all 0.19;
   - both shadows `coverage_ok=true`, reason `ok`, `feeds_decision=false`;
   - no checked Brain4/replacement log errors.
9. Confirmed repo/live hashes matched for the three response scripts, candidate
   package and Step 6a design before this documentation transaction.
10. Storage-dashboard search found no Step 6a shadow reference. Combined
    automation/script config search was partial for YAML-defined objects; local
    and live YAML scans cover those files.

## Command failure and recovery

`scp` failed with `subsystem request failed on channel 0` because the SSH add-on
did not provide the SFTP subsystem. No live file changed. Recovery: verified the
previous identical read-only replay harness still existed at
`/tmp/brain4_widened_review_rerun.py`, then executed it through the Core
container via SSH stdin.

The first staged `git diff --cached --check` returned exit 2 because Markdown
hard-break spaces were flagged as trailing whitespace. Recovery: replaced those
hard breaks with blank-line-separated metadata, re-synced the affected live
documents and reran the check cleanly.

## Files touched

Repository:

- `docs/brain_v4/step6a-scope-audit-response-re-review-20260731.md`
- `config/docs/brain_v4/step6a-scope-audit-response-re-review-20260731.md`
- `docs/START_HERE.md`
- `config/docs/START_HERE.md`
- `docs/brain_v4/CURRENT_STATE.md`
- `config/docs/brain_v4/CURRENT_STATE.md`
- `brain-handoff.md`
- `config/scripts/brain4_documentation_audit.py`
- this session log

Live documentation after sync:

- `/config/docs/brain_v4/step6a-scope-audit-response-re-review-20260731.md`
- `/config/docs/START_HERE.md`
- `/config/docs/brain_v4/CURRENT_STATE.md`
- `/config/scripts/brain4_documentation_audit.py`
- `/config/docs/session_logs/20260731_193929_aest__session_log__step6a_scope_audit_response_re_review.md`

## Next actions

1. Scan `configuration.yaml` itself and de-duplicate resolved paths.
2. Add an inline-consumer fault case and assert the intended diagnostic, not
   only a non-zero exit.
3. Harden include/path handling and path-scoped allowlists.
4. Implement the exact two-file/three-consumer cutover only after review.
5. Commit and run rendered fault-path proofs for stale forecast, stale price,
   unavailable helper, temporal gap and overlap conflict.
6. Keep v3 live; do not repoint the bridge horizon.
