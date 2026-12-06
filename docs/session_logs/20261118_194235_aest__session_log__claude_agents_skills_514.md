# Session log — Claude Code project skills and agents (AB#514)

- **Timestamp:** 2026-11-18 19:42 AEST
- **AI-WRITE-SYNC:** saffron-ibis-turret-2749 (previous observed: cobalt-moorhen-trellis-6052)
- **Host/context:** Claude Code on Rich's Mac; live host `ssh ha` used only to
  mirror this log
- **Work Items:** Feature AB#513 (parent Epic 318), User Story AB#514,
  Tasks AB#515-518, Test Case AB#519 (Tested By 514)
- **Lane:** Repository-only tooling change. No Home Assistant configuration,
  helper, automation, live-system or physical-device change.

## Scope

Rich asked for project-level Claude Code skills and agents that encode the
workspace operating contract, including Azure DevOps support. The workspace had
none under `.claude/`; only a Codex skill at
`.codex/skills/home-assistant-operator/` (left unchanged).

## Actions performed

- Read `AGENTS.md`, `docs/devops/*`, `docs/AI_WRITE_SYNC_PROTOCOL.md`,
  `docs/SESSION_LOG_PROTOCOL.md`, `docs/START_HERE.md` (sections 0-1, 3a, 6-8),
  the Codex skill, recent session logs and commit conventions.
- Created Boards items 513-519 with `az boards`, with parent links and
  the `Tested By` link; Test Case steps in `Microsoft.VSTS.TCM.Steps`.
- Created branch `work-item/514-claude-agents-skills` from HEAD (`21da628`).
- Wrote eight skills and four agents (below).

## Files touched (remote + local)

Local (new):

- `.claude/skills/ha-operator/SKILL.md` (AB#515)
- `.claude/skills/live-drift-check/SKILL.md` (AB#515)
- `.claude/skills/ha-deploy/SKILL.md` (AB#515)
- `.claude/skills/ado-boards/SKILL.md` (AB#516)
- `.claude/skills/ado-pr/SKILL.md` (AB#516)
- `.claude/skills/write-sync/SKILL.md` (AB#516)
- `.claude/agents/ado-steward.md` (AB#516)
- `.claude/skills/battery-replay/SKILL.md` (AB#517)
- `.claude/skills/experiment-scaffold/SKILL.md` (AB#517)
- `.claude/agents/ha-diagnostician.md` (AB#518)
- `.claude/agents/safety-reviewer.md` (AB#518)
- `.claude/agents/drift-auditor.md` (AB#518)
- This session log

Remote: `/config/docs/session_logs/20261118_194235_aest__session_log__claude_agents_skills_514.md` (mirror only).

`.claude/settings.local.json` is ignored globally and was not committed.
Pre-existing uncommitted changes (`config/automations.yaml`,
`config/configuration.yaml`, `docs/alarmo-behaviour.md`, untracked packages and
logs) were left untouched and excluded from the commit.

## Validation evidence

- Test Case AB#519 step 1: 8 `SKILL.md` + 4 agent files present; every file
  has `name` and `description` frontmatter (parsed with Ruby YAML). **Pass.**
- Step 2: all four agents declare `tools: Bash, Read, Grep, Glob`; none has
  Edit, Write or NotebookEdit. **Pass.**
- Step 3 (listing in a fresh Claude Code session): **not yet run**; needs a
  new session.
- Credential scan over `.claude/skills` and `.claude/agents`: no
  credential-like values.
- Checked doc references used by the skills (`docs/brain_v4/CURRENT_MODEL.md`,
  `docs/brain_v5/DESIGN.md`, START_HERE section numbering).

## Outcome

PASS_WITH_NOTES. The deliverable is complete; Test Case 519 step 3 is pending
a fresh session.

## Next actions

- Rich: open a new Claude Code session in the workspace, confirm the 8 skills
  and 4 agents are listed, and record step 3 on AB#519.
- Bash-allowed agents are read-only by instruction, not by sandbox; consider
  adding permission rules in `.claude/settings.json` if stricter enforcement is
  wanted.
- Optional: retire or point the Codex skill at the Claude skill to avoid two
  diverging copies.
