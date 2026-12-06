# Workspace operating instructions

Live `/config` on Home Assistant is the source of truth and the git working
tree. Git is the change record and offsite backup. There are no work items,
PRs, branches-by-default, AI-WRITE-SYNC markers, or NUC/ADO sync steps
(retired 2026-12-06).

## Making a change
1. Edit `/config` directly (or via the HA UI / MCP tools).
2. Validate: config check or reload the domain, then check the logs.
3. Commit to `main` with a message saying what changed and why, then
   `git push`. Stage only the files you changed. The commit message replaces
   session logs.

## Approval
- Just do it: automations, scripts, dashboards, helpers, tuning, fixes.
- Ask the user first: security or credentials; locks, doors, garage, alarm;
  network; removing integrations or devices; bulk deletes; restarts when the
  user is away.

## Guardrails
- Never commit secrets. Credentials go in `secrets.yaml` (`!secret`) or
  `/config/.secrets/` for shell scripts. Both are gitignored.
- No `*.bak` copies: git history is the backup. `.gitignore` drops them.
- A nightly job commits any drift as "auto: snapshot" so UI-made changes
  are captured.
- Branches only for long-running experiments, never as a requirement.
- Open items live in `/config/TODO.md`.

Read-only inspection (files, logs, state, git) needs no approval.
