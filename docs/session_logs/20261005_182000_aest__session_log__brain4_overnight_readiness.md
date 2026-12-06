# Brain4 overnight load — sun-window readiness repair

Timestamp: 2026-10-05 18:20 AEST
AI-WRITE-SYNC: maple-cobalt-heron-2836
Host/context: isolated branch `work-item/422-overnight-startup-refresh` worktree; no live package deployment.
Work Item: AB#422 — https://dev.azure.com/willisss/Home%20Assistant/_workitems/edit/422
Scope: Prevent the startup refresh automation from accepting fabricated night-window fallback values while `sun.sun` is unavailable or its next-event timestamps are invalid.

## Baseline

Reviewed the branch's prior session log and change. It records the existing startup refresh behavior, prior isolated HA regression coverage, and that the repair was installed live. The review found that the window template sensors can publish `12` hours and `0` offset when sun attributes are missing, allowing the new readiness predicate to pass before real inputs arrive.

## Change

Added availability conditions to both night-window template sensors. They now require `sun.sun` to be in a known horizon state and both `next_rising` and `next_setting` to parse as future timestamps. When this evidence is missing, the window sensors become unavailable; the command-line sensor availability and startup automation readiness predicate then remain false until valid inputs arrive. No actuator or live entity is changed by this candidate.

## Validation

- Ruby YAML parser accepted the edited package.
- `git diff --check` passed.
- No Home Assistant regression tests or configuration check were run in this offline candidate worktree.
- No live package was written or deployed.

## Files touched

- `config/packages/brain4_load_shadow.yaml`
- `config/docs/session_logs/20261005_182000_aest__session_log__brain4_overnight_readiness.md`

## Outcome

PASS_WITH_NOTES. The invalid-input path now fails closed at the source sensor layer. Before any live deployment, compare the current live package and run the repository's required configuration validation; deployment remains unperformed.

## Next actions

Review this scoped commit, then reconcile it through the normal Azure PR path. Observe the next natural Home Assistant startup before considering the repair operationally proven.
