# Session Log

## Timestamp (AEST)
- 2026-05-23 08:22:09 AEST

## Host / Context
- Local repo: `/Users/rich/HomeAssistant`
- Remote host: Home Assistant via `ssh ha`
- Session scope: Solcast recorder snapshot fix, validation, commit, and GitHub push

## Scope
- Fix the Solcast detailed forecast snapshot so recorder can store it without template errors or attribute-cap drops.
- Validate on live Home Assistant.
- Commit locally and push to GitHub.

## Actions Performed
1. Audited local and live references for the Solcast snapshot entity.
2. Confirmed the prior combined sensor `sensor.solcast_detail_snapshot` had moved past datetime serialization errors but was still exceeding Home Assistant's 16 KB recorder attribute cap.
3. Verified the Brain4 replay code already expects split Solcast entities:
   - `sensor.solcast_detail_snapshot_today`
   - `sensor.solcast_detail_snapshot_tomorrow`
4. Updated `config/templates.yaml` to replace the single combined Solcast snapshot with two split sensors that mirror each day's native `detailedForecast` list.
5. Updated `docs/brain_v4/CURRENT_STATE.md` to reflect the split-snapshot design.
6. Synced the updated files to the live HA box.
7. Ran live config validation.
8. Restarted Home Assistant.
9. Verified the fix by checking fresh post-restart logs twice, including a minute-boundary follow-up to catch the old recurring recorder warnings.
10. Committed locally as `8adbbe9 fix: split solcast detail snapshots for recorder`.
11. Pushed `main` to GitHub.

## Files Touched
### Local
- `/Users/rich/HomeAssistant/config/templates.yaml`
- `/Users/rich/HomeAssistant/docs/brain_v4/CURRENT_STATE.md`

### Remote
- `/config/templates.yaml`
- `/config/docs/brain_v4/CURRENT_STATE.md`
- `/config/docs/session_logs/20260523_082209_aest__session_log__solcast_split.md`

## Validation Evidence
### Before changes
- Live HA logs showed recurring warnings:
  - `State attributes for sensor.solcast_detail_snapshot exceed maximum size of 16384 bytes. Attributes will not be stored`
- Previous combined-sensor path had already stopped the raw datetime serialization crash, but recorder still could not keep the payload.

### Intermediate attempt / recovery
- A first reduced-payload template used list `.append()` inside Jinja and failed under Home Assistant's template sandbox with:
  - `SecurityError: access to attribute 'append' of 'list' object is unsafe`
- That attempt was replaced with the simpler native split-day payload approach.

### After changes
- `python -m homeassistant --script check_config -c /config` succeeded.
- Fresh post-restart log check over the last 45 seconds returned no matches for:
  - `solcast_detail_snapshot`
  - `16384 bytes`
  - `datetime is not JSON serializable`
  - `TemplateError`
- Additional minute-boundary log check over the last 75 seconds also returned no matches for those patterns.
- Git status after push:
  - `## main...origin/main`

## Outcome
- PASS_WITH_NOTES

## Next Actions
- Optional cleanup: remove the stale old `sensor.solcast_detail_snapshot` entry from HA entity/restore storage if you want the legacy entity name to disappear from old restore snapshots and the registry UI.
- Brain4 direct live-state verification still benefits from a cleaner low-risk query path than restore-state when we do future audits.
