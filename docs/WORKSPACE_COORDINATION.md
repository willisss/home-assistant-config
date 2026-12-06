# Workspace coordination

The NUC checkout is authoritative for all connected machines. This policy is
mirrored on Home Assistant at `/config/AGENTS.md` and
`/config/docs/WORKSPACE_COORDINATION.md`.

Read-only work is pre-authorized: inspect files, Git state and history, logs,
configuration, service state, and command output without requesting approval.
It does not authorize changes to files, services, Git history, or external
systems.

For every tracked change, synchronize edits to the NUC, validate them, write a
remote session log, synchronize that log back to the NUC, commit and push
`origin/main`, then pull the committed NUC state to every connected working
mirror before it resumes work. Never include unrelated existing changes.
