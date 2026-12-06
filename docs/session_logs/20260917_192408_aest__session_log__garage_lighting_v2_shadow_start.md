# Session log — Garage Lighting V2 shadow start

**Timestamp (AEST):** 2026-09-17 19:24:08 AEST
**AI-WRITE-SYNC:** `meridian-radar-trellis-4062`

## Host and scope

- Workspace: `/Users/rich/HomeAssistant`
- Work Item: Azure Boards #350, garage-entry safety logic reconciliation
- Lane: scoped radar setting repair plus V2 observation-only package
- Owner: `PM Mirror - Garage` remains the only automatic writer for ceiling,
  bench, and bikes circuits.

## Actions performed

1. Compared the live and workspace `presence_model.yaml` files. They differ in
   the live entry-prime/night-gate changes and a Frigate source correction, so
   neither copy was overwritten.
2. Set only `number.garage_presence_radar_2_presence_timeout` from 0 to 10
   seconds, as explicitly authorised. Radar sensitivity and ranges were not
   changed.
3. Added a separate `garage_lighting_v2_shadow` package with an off-by-default
   observation kill switch, radar configuration checks, entry/session
   breadcrumbs, a door-open watchdog, source-context observation, and
   promotion-status gates. It has no `light.*` or `switch.*` service action.
4. Replaced the initial `counter` breadcrumbs with reloadable `input_number`
   helpers after confirming no `counter.reload` service exists. The live V2
   package was then reconciled to that correction.
5. Added the isolated local PyYAML validation dependency in `.venv` from
   `requirements-dev.txt`; it is intentionally not installed in Home Assistant
   Core. Updated the V2 design with this two-stage validation practice.
6. Tightened the source observer: a state change with a context parent remains
   an automation/integration observation, but cannot satisfy external/manual
   promotion evidence or create an `EXTERNAL_MANUAL` shadow decision.

## Files touched

- Local: `config/packages/garage_lighting_v2_shadow.yaml`
- Local: `docs/garage-lighting-v2-design.md`
- Local: `requirements-dev.txt` and `.gitignore` (`.venv/` ignored)
- Local: this session log
- Live: `number.garage_presence_radar_2_presence_timeout` changed through Home
  Assistant; `packages/garage_lighting_v2_shadow.yaml` deployed after
  validation.
- Live planned: this session log will be mirrored to
  `/config/docs/session_logs/` after the path-scoped commit.

## Validation evidence

- The Radar 2 `number.set_value` call returned HTTP 200.
- Zigbee2MQTT immediately published Radar 2 with `presence_timeout: 10`; Home
  Assistant now reports the number as 10.
- Initial local Python YAML validation failed because PyYAML was absent. This
  was recovered with an isolated `.venv` using PyYAML 6.0.3; both PyYAML and
  Ruby YAML parses then passed.
- The initial package used `counter` helpers. `counter/reload` returned HTTP
  400 and the counter entities were absent, so the package was corrected to
  `input_number` helpers before the final deployment.
- An initial `scp` transfer failed because the HA SSH add-on does not provide
  an SFTP subsystem; an unsupported local `rsync --chmod=F644` option also
  failed. Plain `rsync` followed by remote `install -m 0644` succeeded.
- Home Assistant `check_config -c /config` passed after each scoped live
  package deployment. `input_number.reload`, `template.reload`, and
  `automation.reload` each returned HTTP 200 after the final package.
- Local and live final package SHA-256 values match:
  `0c3fab9a4e9f7a559266e1501700190051c05d816841337fc5ce249869c74ca4`.
- Static audit found no `light.*` or `switch.*` service call. No direct
  light/garage-door service call was issued by this work; the V2 shadow is
  active and both radar configuration checks are `on`.
- Final shadow evidence: decision `IDLE`, promotion
  `SOAKING_NEEDS_ENTRY_EVENT`; all three V2 observer automations are `on`.

## Outcome

**PASS_WITH_NOTES.** The hardware timeout correction is applied. The V2 shadow
is deployed, active, and observation-only; it cannot operate lights. It has no
certified-entry or verified external-action sample yet.

## Next actions

1. Run a controlled HomeKit on/off test to capture source context, then begin
   the seven-night soak.
2. Observe a real certified door-entry event and record its shadow evidence.
3. Do not cut over a V2 writer until the documented promotion gates pass and a
   reviewed, explicit approval authorises that separate change.
