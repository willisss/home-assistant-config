# Session log — Step 6a final promotion review

**Date:** 2026-08-01 13:52 AEST
**AI-WRITE-SYNC:** `copper-kookaburra-vista-2048`
**Previous sync marker confirmed:** `tawny-frangipani-quartz-8890`
**Reviewed commits:** `86a016246fec20aecf2cd04094ceedb611862683`,
`cb76c8f270b59ccacff99ee26ecb6278896f04f7`

## Scope

Final adversarial review and binary promotion decision for Brain4 Step 6a. This
transaction writes documentation and its audit inventory only. No Home Assistant
entity, helper, automation, package logic, service, actuator or `.storage` state
was changed.

## Outcome

**Overall: FAIL.** The current v3 deployment and inert Step 6a shadows pass the
safety/isolation review, but pricing-only promotion fails and whole-path Step 6a
remains `NO-GO`.

Blocking evidence:

1. The required two-file/three-consumer cutover is absent; all four harness
   structure checks fail and v3 correctly remains live.
2. The new fault-path renderer uses synthetic gate/outcome snippets rather than
   the actual decision, reason and risk templates. Its five fault labels do not
   produce five distinct injections.
3. The scope audit false-passes a valid consumer in a file included by another
   included YAML file.
4. The proof is outside the normal regression and cannot render from the Core
   container execution context because its API calls receive 401 responses.

## Validation and recovery notes

- Confirmed the prior marker in git and the newest live session log before the
  write; selected a collision-free marker for this transaction.
- Normal local and live regressions passed: 139 engine/surface checks, current
  scope invariant, 18 scope-audit tests and documentation audit.
- HA configuration validation passed; Core/Supervisor/OS were healthy and
  supported; Repairs and Brain4 system errors were empty.
- Live Brain4 was armed, fresh, in `Auto`, at `Self Use`; the latest apply trace
  was a safe no-op. Both Step 6a shadows remained non-consuming.
- The proof command in the Core container completed with `0 passed, 19 failed`
  because every API render returned 401. Diagnosis/recovery was to run it in its
  intended SSH add-on context, which reproduced `15 passed, 4 failed`; the
  context mismatch is retained as a promotion blocker rather than hidden.
- A disposable isolated config fixture under `/private/tmp` reproduced the
  nested-file include false-pass without changing repository or live config.
- Engine/control packages were unchanged by the reviewed commits, so the prior
  1,470-sample full-July replay remains the applicable whole-path evidence.

## Files written

- `/config/docs/START_HERE.md`
- `/config/docs/brain_v4/CURRENT_STATE.md`
- `/config/docs/brain_v4/step6a-final-promotion-review-20260801.md`
- `/config/docs/session_logs/20260801_135226_aest__session_log__step6a_final_promotion_review.md`
- `/config/scripts/brain4_documentation_audit.py`
- Canonical repository counterparts and `brain-handoff.md`

Canonical review: `docs/brain_v4/step6a-final-promotion-review-20260801.md`.
