# Branch reconciliation correction

Timestamp: 2026-10-05 18:30 AEST
AI-WRITE-SYNC: willow-marble-ibis-2195
Host/context: local `work-item/421-overnight-startup-diagnosis` worktree.
Scope: Correct an accidental local cherry-pick during review-branch preparation.

## Actions

The observation-only roller-door candidate commit was unintentionally applied to
this active local branch rather than its isolated review worktree. No pre-existing
dirty files overlapped the candidate paths. A history rewrite was rejected by the
automatic approval review, so the candidate is being reverted with a normal Git
inverse commit. This restores the active branch's content while retaining an
auditable correction record.

## Files affected

The inverse removes only the five paths introduced by the accidental candidate
commit: its package, script, design, test, and session log. This new log records
the correction. Existing modified and untracked Alarmo/presence files are not
part of the corrective commit.

## Validation

- Staged paths were inspected before committing.
- The correction does not alter live Home Assistant configuration or devices.
- The session-log mirror is verified by SHA-256 after writing.

## Outcome

PASS_WITH_NOTES. The active branch is restored through a non-history-rewriting
revert. The candidate remains separately available for review-branch preparation.

## Next actions

Create the roller-door review branch from current Azure main in its isolated
worktree, then replay the candidate there only.
