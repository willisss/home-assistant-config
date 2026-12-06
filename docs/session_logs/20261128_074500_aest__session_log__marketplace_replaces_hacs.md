# Session log — Marketplace replaces HACS (docs)

AI-WRITE-SYNC: heron-marlin-quill-4826

1. **Timestamp:** 2026-11-28 07:45 AEST
2. **Marker:** `heron-marlin-quill-4826`. Previous marker observed and flagged to
   Rich: `juniper-avocet-lantern-5307` (commit `827e493`, branch
   `work-item/521-ev-below-reserve-peak-defer`).
3. **Host/context:** Claude Code in the HA container, writing to the NUC ADO
   worktree `../ha-ado-marketplace-doc` on branch
   `work-item/522-marketplace-replaces-hacs`, created from `origin/main` `05b7306`.
4. **Scope:** AB#522. Document that HA 2026.11 Marketplace replaces HACS, plus
   install instructions for agents and people. Docs only, no live config change.
5. **Actions:**
   - Checked live HA: version 2026.11.3; the `marketplace` integration is
     loaded and has taken over the former HACS entry.
   - Read `marketplace/info`: `github_connected: true`, `warning_accepted: false`.
   - Read the official Marketplace docs and the 2026.11 release notes.
   - Read core `marketplace/websocket/*` at tag 2026.11.3 for the command names.
   - Added `docs/marketplace.md` and a pointer to it in `AGENTS.md`.
6. **Files touched:**
   - Repo: `docs/marketplace.md` (new), `AGENTS.md` (pointer),
     `config/docs/session_logs/20261128_074500_aest__session_log__marketplace_replaces_hacs.md`.
   - Live: the same session log mirrored to `/config/docs/session_logs/`.
7. **Validation:**
   - `marketplace/info` and `marketplace/repositories/list` ran against live
     HA without errors.
   - The command names match core source at tag 2026.11.3.
   - The commit is path-scoped to these three files.
8. **Outcome:** PASS_WITH_NOTES. The doc is on a branch with a PR and is not
   merged.
9. **Next actions:**
   - Rich accepts the Marketplace warning in the UI.
   - Then the agent moves map-card and ha-mammotion-assets from the hand-copied
     files to Marketplace installs (AB#522 follow-up).
   - The ha-mcp `hacs` tools need updating upstream.
