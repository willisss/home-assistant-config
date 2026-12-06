# Session log — Garage Lighting V2 ADO traceability

**Timestamp (AEST):** 2026-09-18 18:02:24 AEST
**AI-WRITE-SYNC:** `fable-garage-circuit-5729`

## Host and scope

- Workspace: `/Users/rich/HomeAssistant`
- Lane: planning, governance, and documentation only
- Home Assistant configuration and physical devices: not changed

## Actions performed

1. Audited Azure Boards hierarchy and found Task #350 incorrectly nested under
   the Azure Repos migration User Story #321. It is a garage source
   reconciliation task, not migration work.
2. Created Feature #358, *Home Assistant — Garage lighting safety V2*, and
   User Story #359, *establish and soak garage lighting V2 safety controls*.
3. Re-parented Task #350 beneath #359, preserving it as the open source
   reconciliation task. Created and closed Task #360 for the completed
   observation-only shadow rollout; created Task #361 for the controlled
   HomeKit test and seven-night soak evidence.
4. Created the Azure DevOps Wiki page `Garage Lighting V2` as a navigation
   layer. It links the Feature, Story, and Tasks and explicitly says the
   versioned repository design is canonical.
5. Replaced the initially abbreviated Wiki and Story acceptance criteria with
   the exact eight-test promotion gate from `docs/garage-lighting-v2-design.md`.
6. Added GitHub Copilot and change-control guidance requiring structured Azure
   Boards fields where practical and exact, not summarised, safety-critical
   acceptance criteria.
7. Created eight native Azure Boards Test Cases (#362, #367–#373), linked each
   to User Story #359 using `Tested By`, and populated each case's native
   `Microsoft.VSTS.TCM.Steps` field with the canonical action and expected
   result. The Description holds preconditions and evidence requirements.
8. Updated the Wiki acceptance-test table to link each canonical test directly
   to its native Test Case.

## Files touched

- Local: `.github/copilot-instructions.md`
- Local: `docs/devops/change-control.md`
- Local: `docs/devops/azure-boards-test-case-guidance.md`
- Local: `docs/devops/README.md`
- Local: `docs/garage-lighting-v2-design.md`
- Local: this session log
- Live planned: this session log only, mirrored to
  `/config/docs/session_logs/` after the path-scoped commit

## Validation evidence

- Azure Boards hierarchy verified as Feature #358 → User Story #359 → Tasks
  #350, #360, and #361.
- User Story #359 has eight `Tested By` Test Case relations. The project
  metadata confirms the native Test Case steps field is
  `Microsoft.VSTS.TCM.Steps`; readback of #362 confirmed it contains its exact
  canonical action and expected result.
- Task #360 is `Closed`; #350 and #361 remain open. No V2 writer cutover is
  implied by any Board state.
- Wiki page path is `/Garage Lighting V2`; its acceptance-test table matches
  the eight tests in the versioned V2 design.
- The initial Azure CLI attempt was blocked by sandbox access to its local log
  directory; authenticated elevated read access recovered this safely. A
  non-existent `wiki page list` command, an unsupported `--project` argument
  on a work-item update, and a parent-link removal missing `--yes` were each
  retried with the supported command syntax before any intended state change.
- The first Test Case relation attempt used an invalid `tested-by` CLI value;
  the project-valid `Tested By` relation then linked all eight cases. A first
  metadata query was too broad and a subsequent null-sensitive filter failed;
  a filtered read then confirmed `Microsoft.VSTS.TCM.Steps` as the actual
  native steps field before it was populated. A final Azure CLI field-key query
  was invalid; JSON parsing recovered the readback and confirmed all eight
  cases are in `Design` with non-empty native Steps and #359 has eight
  `Tested By` relations.
- No Home Assistant service, reload, device setting, or actuator command was
  issued.

## Outcome

**PASS.** Garage Lighting V2 is now represented by the correct Feature-level
delivery hierarchy and a Wiki navigation page, with exact acceptance criteria
in the Wiki and delivery User Story, plus linked native Test Cases using the
project's structured steps field.

## Next actions

1. Complete Task #350 only after the live entry-prime/night-gate source is
   reconciled into reviewed configuration without overwriting unrelated work.
2. Complete Task #361 after controlled HomeKit evidence, a certified entry, and
   seven-night shadow review. Any writer promotion is a separate reviewed
   change under Feature #358.
