# Session Log — Presence Model reconciliation

- Timestamp: 2026-09-11 07:27:34 AEST
- AI-WRITE-SYNC: cobalt-oriole-parallax-5083
- Host/context: NUC workspace and Home Assistant host via `ssh ha`
- Scope: preserve local work, reconcile the workspace to shared `main`, and
  record the live garage-entry package
- Outcome: PASS

## Actions performed

- Preserved the complete previous workspace state on the pushed branch
  `safety/pre-reconcile-20260911` at `4849363`.
- Reset the active NUC `main` checkout to current `origin/main` (`a9e01d0`).
- Restored only `config/packages/presence_model.yaml` because its SHA-256
  matches the live HA package exactly.

## Validation evidence

- The restored package parses as YAML.
- Local and live SHA-256: `c326a7948d68f7a48128fe3cf4216f17d155565bcc07c1bb8c6ee01768354339`.
- The recovery diff contains 135 additions and 20 deletions, limited to the
  Presence Model package.

## Next actions

- Commit and push this package and session log to `origin/main`.
- Keep the safety branch until the recovered package has been observed live.
