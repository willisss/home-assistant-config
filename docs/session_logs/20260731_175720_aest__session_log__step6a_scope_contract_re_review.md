# Session log: Step 6a scope/contract re-review

**When:** 2026-07-31 17:57 AEST
**Reviewed commit:** `557f9db5d6fd10bcea606f4101a8eb6d85edf66c`
**Observed predecessor AI-WRITE-SYNC:** `jarrah-tempest-quill-2073`
**AI-WRITE-SYNC:** `ochre-cassowary-tide-7318`
**Host/context:** `/Users/rich/HomeAssistant`, live HA
`hassio@192.168.1.9`, Core 2026.7.3 / Supervisor 2026.07.5 / HAOS 18.1.
**Outcome:** `FAIL` for pricing-only promotion readiness; current inert shadow
and live system `PASS`. Whole-path Step 6a remains `NO-GO`.

## Protocol

The predecessor marker was read from both commit `557f9db` and the newest live
session log before the first repository write. The new marker was declared to
Rich and searched across the repository; it was unique.

The Home Assistant best-practices skill guided full consumer discovery,
fail-closed availability/gate review, native trigger syntax review, safe
refactoring checks and configuration validation.

## Scope and actions

- inspected the complete response diff from `ae2fabb` to `557f9db`;
- ran all 139 engine/surface tests locally and live;
- reviewed and adversarially mutated the new scope audit using temporary config
  copies outside the repository;
- inspected every current replacement-price consumer and the proposed cutover
  contract;
- reran the full-July Recorder replay;
- verified source/live hashes, direct Python execution, v3/v4 live states,
  consumer isolation, HA configuration, repairs, logs and the latest apply
  trace;
- wrote the canonical/mirror detailed review and updated both handoff summaries;
- added the new review pair to the documentation parity audit;
- copied only review documentation and the read-only audit update to live
  `/config`.

No Brain4 logic, automation, helper, integration, dashboard, selector, decision
or actuator was changed. No reload or restart was required.

## Findings

### P1 — scope audit false-passes

The clean audit passes, but three temporary mutations also incorrectly passed:

1. remove the optional `unique_id` from the active bridge-required sensor and
   repoint all six horizon reads;
2. add an active `scripts.yaml` consumer of the v4 shadow; and
3. point `--config-root` at an empty directory.

The script discovers expected consumers only through optional `unique_id`,
does not assert they were found, scans no `scripts.yaml`, and treats zero files
as success. The claimed fault tests are not committed as a repeatable harness or
included in the 139-test entry point.

### P1 — cutover contract is not fail-closed

The contract says one file changes and no consumers change, then requires
coverage fail-safe wiring in both decision/reason twins in a second file. The
candidate continues publishing a numeric state when `coverage_ok` is false, so
preserving its entity ID alone leaves all current consumers ignoring the gate.

The exact plan must gate `brain4_replacement_risk_acceptable` and both twins,
including unavailable/missing gate attributes, and test rendered fault paths.

### P2 — stale detailed documentation

The design's §10 still says the widened replay has not run, and the candidate
header still says 71 tests rather than 139. Handoff summaries were corrected in
this transaction; those implementation documents remain follow-up work.

## What passed

- current-price reference now uses actual-latest state and fails closed;
- engine/surface tests: **139 passed, 0 failed**, local and live;
- Python compilation: pass;
- documentation audit: **PASS**, 63 helpers / 218 references;
- source/live hashes for all `557f9db` artifacts: exact;
- canonical/mirror design parity: exact;
- Home Assistant configuration: valid;
- repairs, including dismissed: none;
- Brain4/replacement system errors: none;
- v3 remained the only live replacement-price input;
- Jinja/Python shadows: 0.1817, exact parity, all gates true, inert;
- Brain4/inverter: `Self Use`; latest apply trace finished normally as a no-op.

Full-July replay: 1,466 samples, zero coverage failures, 27 natural
`BRIDGE_SHORT` Force Charge samples and the known one-request whole-path loss
unchanged. Pricing-only scope leaves that live path untouched.

## Command failures and recovery

1. A source search named a non-existent `.github` directory and returned an
   `rg` path error. It was rerun against existing directories and completed.
2. The first replay launch copied the script to the host `/tmp`, then attempted
   to execute the same path inside the container; it was not visible there and
   Python returned “No such file or directory”. The same read-only script was
   streamed into the container over stdin and completed successfully.

Neither failure changed repository or live configuration.

## Files touched

Repository and live mirror:

- `docs/START_HERE.md`
- `config/docs/START_HERE.md`
- `docs/brain_v4/CURRENT_STATE.md`
- `config/docs/brain_v4/CURRENT_STATE.md`
- `docs/brain_v4/step6a-pricing-only-scope-contract-re-review-20260731.md`
- `config/docs/brain_v4/step6a-pricing-only-scope-contract-re-review-20260731.md`
- `config/scripts/brain4_documentation_audit.py`
- this session log

## Next actions

1. Keep v3 live and Step 6a shadow-only.
2. Fix the scope audit's missing-root, missing-consumer and active-surface
   coverage; commit repeatable adversarial tests.
3. Replace the contradictory cutover prose with an exact fail-closed consumer
   diff and rendered fault-path tests.
4. Reconcile the stale §10 and candidate test-count header.
5. Re-run the complete acceptance sequence before requesting promotion.
