# Session Log

- Timestamp (AEST): 2026-06-26 19:38:07
- Host/context: Local workspace `/Users/rich/Documents/New project` modifying live Home Assistant via `ssh ha`
- Scope: Verify and implement Brain4 freshness-model changes on the current live package: split hard operational freshness from forecast freshness, and remove raw `sensor.fox_battery_soc` from the hard fast-freshness gate

## Actions Performed

1. Re-checked the live Brain4 model before editing:
   - confirmed `sensor.brain4_data_fresh` was still the hard gate used by Brain4 decision/apply logic
   - confirmed the live freshness sensor still treated raw `sensor.fox_battery_soc` as a fast source
   - confirmed the live package already had a fast SoC integrator (`sensor.brain4_fast_soc_kwh` / `sensor.brain4_fast_soc_pct`)
2. Read Home Assistant safe-refactoring guidance before modifying existing config.
3. Pulled live working copies of:
   - `/config/packages/brain4_shadow.yaml`
   - `/config/packages/brain4_apply.yaml`
4. Patched `brain4_shadow.yaml` to:
   - keep `sensor.brain4_data_fresh` as the hard operational gate
   - switch the battery member of that gate from raw `sensor.fox_battery_soc` to `sensor.brain4_fast_soc_kwh`
   - split non-blocking forecast freshness into new `sensor.brain4_forecast_data_fresh`
   - split non-blocking raw SoC anchor freshness into new `sensor.brain4_soc_anchor_fresh`
   - expose forecast/anchor freshness details as attributes on `sensor.brain4_data_fresh`
5. Patched `brain4_apply.yaml` comment headers so the live write-path documentation matches the new semantics.
6. Backed up the live package files under `/config/packages/_archive/` before writing changes.
7. Wrote the patched files back to the HA host.
8. Validated the full HA config inside the live `homeassistant` container with:
   - `python -m homeassistant --script check_config -c /config`
9. Restarted the `homeassistant` container so the package changes were loaded.
10. Checked startup logs and entity-registry presence for the new freshness entities.

## Files Touched

### Local

- `/Users/rich/Documents/New project/docs/session_logs/_mirror_from_ha/20260626_193807_aest__session_log__brain4_operational_fresh_split.md` (created)
- `/private/tmp/brain4_shadow.yaml` (temporary working copy)
- `/private/tmp/brain4_apply.yaml` (temporary working copy)

### Remote

- `/config/packages/brain4_shadow.yaml` (modified)
- `/config/packages/brain4_apply.yaml` (modified)
- `/config/packages/_archive/brain4_shadow.yaml.pre_operational_fresh_split_20260626_185306` (created backup)
- `/config/packages/_archive/brain4_apply.yaml.pre_operational_fresh_split_20260626_185306` (created backup)
- `/config/docs/session_logs/20260626_193807_aest__session_log__brain4_operational_fresh_split.md` (to be created remotely from this mirror)

## Validation Evidence

- Live-model verification before change:
  - `/config/packages/brain4_shadow.yaml:184-223` previously defined `sensor.brain4_data_fresh`
  - that live sensor included raw `sensor.fox_battery_soc` in the fast set
  - `/config/packages/brain4_apply.yaml:156-167`, `191-200`, and `252-254` used `sensor.brain4_data_fresh` as the effective-mode and apply gate
  - `/config/packages/brain4_shadow.yaml:127-177` already defined `sensor.brain4_fast_soc_kwh` / `sensor.brain4_fast_soc_pct`
- Post-change config validation:
  - `sudo docker exec homeassistant python -m homeassistant --script check_config -c /config`
  - result: `Testing configuration at /config` with exit code `0`
- Restart validation:
  - `sudo docker restart homeassistant` completed successfully
  - startup log scan found no Brain4/template parser errors linked to the patch
- Entity-registry presence after restart:
  - `sensor.brain4_data_fresh` present
  - `sensor.brain4_forecast_data_fresh` present
  - `sensor.brain4_soc_anchor_fresh` present

## Outcome

`PASS_WITH_NOTES`

The requested live-model re-check confirmed the original diagnosis was still true on the current active Brain4 package. The hard freshness gate has now been narrowed to operational inputs, forecast freshness has been split into a non-blocking sensor, and raw Fox SoC has been removed from the hard fast-freshness path and retained only as a slower anchor-health warning.

## Next Actions

1. Watch the next 24-48 hours of Brain4 decision logs to confirm `SAFE_HOLD_STALE` drops materially.
2. If stale holds remain dominated by battery freshness, consider whether `sensor.brain4_fast_soc_kwh` should use a different age window or whether the master decision template should also migrate away from raw SoC for sell/target thresholds.
3. If desired, add dashboard surfacing for:
   - `sensor.brain4_forecast_data_fresh`
   - `sensor.brain4_soc_anchor_fresh`
