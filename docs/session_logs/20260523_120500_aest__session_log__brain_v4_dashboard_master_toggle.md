# 20260523 12:05 AEST ??? Session Log ??? Brain v4 Dashboard + Master Switch Toggle

## Summary
Rebuilt the standalone Brain dashboard as **Brain v4** and put the cutover master switch front-and-center as a prominent tile at the top. Old name "Brain4 Shadow" / url `dashboard-brain4-shadow` is replaced by "Brain v4" / `dashboard-brain-v4`. Storage filename intentionally unchanged so historic links keep working.

## Actions
1. Rewrote `/config/.storage/lovelace.dashboard_brain4_shadow` (single-line JSON, 5468 bytes) with three sections:
   - **Cutover Master** ??? `input_boolean.brain4_cutover_master` red toggle tile + write gate, desired mode, actual Fox mode, full 4-state alignment list.
   - **Brain v4 Decision** ??? decision, reason, fast SoC, agreement with v2, bridge, market signals, actual Fox mode.
   - **Apply Controls** ??? manual override, write tuning, shadow controls, model assumptions, snapshots, 24h history graph (now also tracking `sensor.brain4_effective_desired_mode` and `select.fox_work_mode`).
2. Patched `/config/.storage/lovelace_dashboards`:
   - `title`: `Brain4 Shadow` -> `Brain v4`
   - `url_path`: `dashboard-brain4-shadow` -> `dashboard-brain-v4`
   - Saved a `.bak_<ts>` of the registry before editing.
3. Validated JSON server-side (`json.load` on both files).
4. Updated `docs/brain_v4/CURRENT_STATE.md` with a new Dashboard section.

## Files touched
- Remote: `/config/.storage/lovelace.dashboard_brain4_shadow`
- Remote: `/config/.storage/lovelace_dashboards` (+ backup)
- Local: `ha/storage/lovelace.dashboard_brain4_shadow.json`
- Local: `docs/brain_v4/CURRENT_STATE.md`

## Validation evidence
- New dashboard view: title `Brain v4`, path `brain-v4`, 3 sections.
- Registry item: `id=dashboard_brain4_shadow`, `title=Brain v4`, `url_path=dashboard-brain-v4`, `show_in_sidebar=true`.
- `input_boolean.brain4_cutover_master` = `off` (unchanged by dashboard edit).
- No inverter or automation state changed.

## Notes
- Sidebar title and url_path are read at HA startup. They will only refresh after the next HA restart (or a manual UI reload). The dashboard contents (cards) refresh on next page load ??? no restart required for the card layout.
- Storage file name is intentionally still `lovelace.dashboard_brain4_shadow` to keep HA's internal id stable. The id is opaque; only title/url_path are user-visible.

## Next actions
- On next HA restart, sidebar will show "Brain v4" pointing at `/dashboard-brain-v4`.
- Continue shadow observation; flip the master toggle from the dashboard when ready for cutover.

