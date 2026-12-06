# Session log: Mitsubishi IR climate pilot (AB#504, AB#505, AB#506, AB#507)

- **Timestamp:** 2026-11-16 17:34 AEST (work began 2026-11-14)
- **AI-WRITE-SYNC:** tamarind-curlew-sextant-2819 (previous observed: quartz-heron-lattice-5172)
- **Host/context:** home.willisss.com via `ssh ha`; Broadlink RM mini 3 `remote.ir_bedroom_master`; MSZ-AP25VGD with SG17B remote
- **Scope:** replace SmartIR's 4,033-code lookup table with a frame generator for the master bedroom pilot, exposing left/right (wide) vane, night mode and econo cool; add an "AC Pilot" dashboard page.

## Process note
The integration files were written before this protocol was read and the marker announced. Marker was announced to Rich before this log and the deploy record were written. Not committed yet.

## Actions performed
1. Decoded all SmartIR 1124 codes to 18-byte Mitsubishi frames; mapped fields (AB#505).
2. Captured SG17B presses with Broadlink learn mode (master bedroom, office): night, wide vane cycle, power. Frames from the remote equal the generated frames byte for byte.
3. Live tests, each with Rich's explicit approval and visual confirmation: power on/off, cool 24, fan only, fan speed, up/down vane, night on/off, wide vane far left and left (AB#506). Right-hand wide vane positions (4, 5) leave the vane at centre on both master bedroom and office units; frames match the remote's own, so this is treated as a hardware limitation.
4. Wrote integration, tests, pilot package and dashboard view; deployed with approval (AB#507): files copied, config check valid, Core restarted at about 17:29, entity verified, view added via Lovelace websocket API.

## Files touched
Local (not committed):
- config/custom_components/mitsubishi_ir/{__init__.py,climate.py,manifest.json,mitsu144.py}
- config/packages/mitsubishi_ir_pilot.yaml
- dashboards/climate_ir_pilot_view.json
- scripts/dev/mitsubishi_ir/test_mitsu144.py
- this log

Live /config:
- custom_components/mitsubishi_ir/ (root-owned, new)
- packages/mitsubishi_ir_pilot.yaml (new)
- Lovelace storage dashboard `dashboard-climate`: view `ac-pilot` appended via `lovelace/config/save`. Backup of the prior config: host `/tmp/dashboard-climate_backup_20261116_173029.json`.
- Helper scripts on host: `/tmp/ha_dash.py`, `/tmp/climate_ir_pilot_view.json`

## Validation evidence
- 11 offline unit tests pass (frames from real SG17B captures, checksum, Broadlink packet round trip).
- check_config before restart: valid; warning only that the new integration was not loaded yet.
- After restart: `climate.master_bedroom_ir` present with hvac, fan, swing, horizontal swing and preset modes; `climate.master_bedroom` (SmartIR) still present.
- Dashboard views after save: ac2, Air Conditioning, ac-pilot.
- Not yet verified: tile feature names `climate-swing-horizontal-modes` and `climate-preset-modes` render in the UI; `current_temperature` (source sensor was `unknown` just after restart); commands from the new entity to the AC; econo cool; i-save.

## Rollback
Delete `/config/packages/mitsubishi_ir_pilot.yaml` and `/config/custom_components/mitsubishi_ir/`, restart Core; remove the view with `python3 /tmp/ha_dash.py dashboard-climate remove-view ac-pilot`. SmartIR was not modified.

## Outcome
PASS_WITH_NOTES (deployed; UI and live command verification pending Rich's testing).

## Next actions
- Rich tests `climate.master_bedroom_ir` from the AC Pilot page; confirm the horizontal swing and preset dropdowns show.
- Validate econo cool on hardware; decide i-save.
- Fix power-sensor thresholds (about 0.3 A) via the repo workflow.
- Capture the lounge unit's remote separately (different model).
- Commit path-scoped with the marker in the commit body once Rich asks.
