# Brain v5 requirements resumption

Timestamp: 2026-11-13 22:02:03 AEST (write-transaction preflight).
AI-WRITE-SYNC: saffron-orbit-cedar-5821
Host/context: Home Assistant intended-state workspace, Azure Boards and limited
read-only Home Assistant orientation. Lane: requirements/documentation.
Work Item: [Task 458](https://dev.azure.com/willisss/Home%20Assistant/_workitems/edit/458),
child of [Feature 448](https://dev.azure.com/willisss/Home%20Assistant/_workitems/edit/448).
Initial tariff orientation: existing Task 445.

## Scope and operator decisions

Rich confirmed that the pricing context is the already recorded Amber change
and selected resuming Brain v5 design rather than tuning Brain4. Rich then
confirmed a self-consumption savings baseline, a 10% normal house-battery
reserve and retention of the current EV policy initially. These choices do
not approve the full requirements baseline or input/output contract.

## Actions performed

1. Read the operating contract, safety handoff, operator skill, bundled HA
   guidance, write/log protocols, current-model/interface documentation and the
   existing tariff/work-item records. Preserved unrelated dirty/untracked work.
2. Identified Task 445 before system-specific tariff orientation; read Feature
   448 and closed Tasks 454/455 to establish the existing planning stage.
3. Confirmed a limited live snapshot around 21:58 AEST: Brain4 armed, shadow
   off, override Auto, applied mode Self Use, bridge SURPLUS. This is a dated
   orientation snapshot, not a health certification or v5 evidence dataset.
4. Compared the three core battery package hashes without copying either tree
   over the other. Economics and core decision files matched. The apply-layer
   mismatch below was preserved and not investigated or repaired in this scope.
5. After Rich selected v5, created Task 458, linked it to Feature 448, and
   created branch `work-item/458-brain5-requirements` from `054a50d`.
6. Wrote `docs/brain_v5/REQUIREMENTS.md` and
   `docs/brain_v5/INPUT_OUTPUT_CONTRACT.md`. Separated agreed policy from
   proposed baseline mechanics and unresolved contract decisions. Included
   tariff/sign/interval treatment, comparison fairness, EV compatibility,
   physical ownership and approval gates.
7. Updated Feature 448's Description and dedicated Acceptance Criteria with
   the confirmed choices; set the feature Active. Its complete requirements
   and contract remain unapproved. No historical evidence package was collected
   for v5 and no downstream design agent was invoked.
8. Published this one session log to its matching live session-log path and
   verified that the remote file is readable and byte-identical.

## Live/repository comparison

| Surface | Repository SHA-256 | Live SHA-256 | Result |
| --- | --- | --- | --- |
| `brain4_economics.yaml` | `57792f7478ee037d7f94bb101de7f92707caeeea8ca3031f0a1e42ef906bf076` | `57792f7478ee037d7f94bb101de7f92707caeeea8ca3031f0a1e42ef906bf076` | Match |
| `brain4_shadow.yaml` | `9204eaa32cc43213f573393d6f5b9376ce05482da300d0fc444b8d90e68febbc` | `9204eaa32cc43213f573393d6f5b9376ce05482da300d0fc444b8d90e68febbc` | Match |
| `brain4_apply.yaml` | `e74b2f5f475bf7bd2bede1d1549e8bb2a9121d806992121dfe40b0bcc3927b71` | `9707235015649fafe8cfdfddf43178706c9b0468eefac1d61a098320c27e4192` | Drift; untouched |

The drift is not a finding that either version is defective. Compare and
reconcile it under tracked work before any future apply-layer reuse/deployment.

## Failures and recovery

- The initial sandboxed Azure CLI command could not write its normal command
  log; the permitted elevated retry exposed an expired saved PAT. The browser
  was signed out, and automatic approval review rejected the saved-account
  sign-in step as not explicitly authorised. No further browser sign-in was
  attempted. Rich subsequently placed a replacement PAT on the clipboard and
  explicitly authorised secure reading. It was passed directly to the CLI's
  login stdin; the secret was not printed, copied into a command argument,
  written to a task file, or recorded here. Login exited successfully and the
  subsequent Boards query succeeded. CLI-managed credential storage was used.
- One orientation search included nonexistent path patterns and returned no
  search results. It was repeated using explicit existing paths; no conclusion
  was drawn from the failed search.
- Three guessed economics entity names returned not-found responses. The
  relevant canonical names were then located in the configuration/interface;
  no availability conclusion or control action was based on those misses.
- The first scoped `git add` could not create `.git/index.lock` inside the
  sandbox. Scoped staging/commit was rerun with approved filesystem access.
  This recovery note was added to the current session log and mirrored again
  only after checking the previous live log hash; no earlier log was changed.

## Files touched

- Local: `docs/brain_v5/REQUIREMENTS.md`.
- Local: `docs/brain_v5/INPUT_OUTPUT_CONTRACT.md`.
- Local: this session log.
- Live: `/config/docs/session_logs/20261113_220203_aest__session_log__brain5_requirements_resumption.md` only.
- Azure Boards: Task 458 and Feature 448.

The draft design documents are repository-only. No production configuration,
helper, automation, controller setting, tariff account or physical device was
changed. No reload or restart was performed. Pre-existing alarm-related changes
and the workspace file were not staged.

## Validation evidence

- Required protocol/doc paths and repository identity checked.
- Previous commit/log marker `ember-garage-beacon-6147` matched locally and live.
- New sync family absent from the worktree and all commit-message history
  before writing.
- Local documentation links checked; the three newly confirmed choices,
  no-double-counting rule and evidence approval gate are present.
- Whitespace validation passed for the scoped documentation changes.
- Repository hashes of the inspected Brain4 packages remained unchanged.
- Task 458's parent relation points to Feature 448. Feature 448 revision 4
  records the updated structured requirements and Active state.
- New log published with a no-overwrite existence check; local/live SHA-256
  parity and remote readability checked before the path-scoped commit.
- YAML/runtime tests were not required for documentation-only changes.

## Outcome

PASS_WITH_NOTES. Brain v5 requirements work has resumed with a concrete,
versioned draft and three additional operator choices. The complete baseline,
input/output contract, evidence package and final controller design remain open.
Feature 448 stays Active. Completing this drafting task is not their approval.

## Next actions

1. Rich reviews the draft and resolves upper SoC, reserve details, operating
   limits, unchanged-EV compatibility, fallback policy and safe control posture.
2. Complete and obtain explicit operator approval of both requirements and the
   input/output contract before historical evidence collection or design handoff.
3. Reconcile existing apply-layer drift before any later deployment proposal.
   Keep Brain4 and the separate EV guard as the current physical owners.

## Rollback

No operational rollback is needed. The documentation commit can be reverted
without changing Home Assistant control. Amend planning fields through Azure
Boards if operator decisions change; preserve this historical session record.
