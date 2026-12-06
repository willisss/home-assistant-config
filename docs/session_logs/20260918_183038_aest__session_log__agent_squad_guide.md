# Session log — central agent squad operating guide

**Timestamp (AEST):** 2026-09-18 18:30:38 AEST

**AI-WRITE-SYNC:** `cedar-orbit-quartz-8264`

## Host and scope

- Workspace: `/Users/rich/HomeAssistant`
- Branch: `docs/agent-squad-operating-guide`
- Work item: [ADO Task #374](https://dev.azure.com/willisss/Home%20Assistant/_workitems/edit/374)
- Owner: Rich; documentation authored by Codex.
- Lane: documentation and operating-model design only.
- No HA configuration, helper, service, automation or physical device changed.

## Baseline and actions

1. Read the workspace agent, source-of-truth, change-control, acceptance-test,
   AI write sync and session-log policies. Observed predecessor marker
   `fable-garage-circuit-5729` in commit `adb8414` and its session log.
2. Checked that the new marker's three-word family was absent from the worktree,
   commit messages and historical file changes before writing.
3. Recorded pre-existing uncommitted work in `config/automations.yaml`,
   `config/configuration.yaml`, `config/packages/presence_model.yaml`,
   `docs/alarmo-behaviour.md`, the September 7 alarmo session log and two new
   alarmo packages. These were excluded from this change.
4. Checked live `/config/docs/devops/agent-squad-operating-guide.md`: absent.
   The new guide is repository-only; the only live write in this transaction
   is the required new session log.
5. Inspected existing migration Work Items #321 and #319. Their scope did not
   fit this guide, so created standalone documentation Task #374.
6. Created the central guide with six roles, six Mermaid diagrams, ADO object
   and state guidance, an assignment/handoff template, concurrency boundaries,
   pipeline/release/recovery design, a worked garage example and phased adoption.
7. Linked the guide from the DevOps documentation index. Left agent instruction
   entry points unchanged: the proposed squad is not activated by this document.

## Files touched

- Local: `docs/devops/agent-squad-operating-guide.md`
- Local: `docs/devops/README.md`
- Local: `config/docs/session_logs/20260918_183038_aest__session_log__agent_squad_guide.md`
- Live mirror: `/config/docs/session_logs/20260918_183038_aest__session_log__agent_squad_guide.md`
- ADO: Task #374, documentation scope and acceptance criteria.
- Temporary local QA artifacts: `/private/tmp/ha-agent-squad-qa/` (not committed).

## Validation evidence

- All relative document links and contents anchors resolved; Markdown fences
   balanced; `git diff --check` passed.
- Rendered all six diagrams with the Mermaid library bundled in the installed
   VS Code, through a loopback-only preview and isolated headless Chrome profile.
   The output reported `PASS: 6 diagrams parsed and rendered` and contained six
   SVG elements. Visually inspected the diagram gallery for missing content,
   broken labels and layout problems.
- Cross-checked the guide against the canonical policies: live reconciliation,
   one writer per actuator, validate-only CI, human release approval, independent
   verification, native Test Cases, exact safety criteria and session logging.
- Explicitly distinguished existing documents and records from proposed role
   files, runtime delegation, future pipelines and unaudited branch settings.
- Confirmed the live session-log destination was absent before its first write.
   Delivery includes a byte-for-byte comparison of the new live mirror; a
   mismatch must be reported rather than treated as success.
- The path-scoped commit records this marker and `AB#374`; its SHA is reported
   in the final handoff rather than embedded in its own contents.

## Command failures and recovery

- The first Azure CLI read was denied access to its local command-log directory;
   approved elevated execution recovered authenticated access.
- The first SSH read was blocked by sandbox networking; approved elevated SSH
   completed the read-only checks.
- A broad Boards query returned no matching output; direct reads of the known
   migration Work Items established their scope without inventing a parent.
- A Task creation specifying `Active` failed because this project's Task type
   does not support that state. Retried without a state override, creating #374
   in its valid default `New` state. The guide explicitly captures this lesson.
- No standalone Node/npm/Mermaid CLI was available; located the installed VS
   Code Mermaid module instead, avoiding a dependency installation.
- The first loopback preview bind was sandbox-blocked; approved local execution
  recovered it. No document content was sent to an external rendering service.
- The staged whitespace check flagged Markdown hard-break trailing spaces in
  the new files; replaced them with blank lines and rechecked before commit.

## Outcome

**PASS_WITH_NOTES.** The central guide is ready for Rich's review. It is a
proposed operating model, not a deployed agent squad. The guide and index are
committed locally on a scoped branch; no push, merge, Wiki publication, agent
runtime configuration or HA configuration deployment is part of this work.

## Next actions

1. Review the central guide and agree the role/handoff model.
2. Publish the documentation branch through the normal reviewed PR workflow.
3. Scope follow-up Work Items for focused role files, ADO mapping and one
   low-risk pilot before automating delegation or enabling production release.

Rollback: revert only this documentation transaction. Preserve its session log
as historical evidence; no operational rollback or actuator action is needed.
