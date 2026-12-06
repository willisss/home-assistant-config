# Kitchen bench light: keep detached-mode Shelly relay on

Timestamp: 2026-11-28 13:10:13 AEST
AI-WRITE-SYNC: pantry-bulbul-trellis-5862
Host/context: HA container Claude Code session, NUC worktree `~/projects/ha-ado-kitchen-relay` (branch `work-item/524-kitchen-relay-keepalive`, off `origin/main` 05b7306). Azure DevOps Work Item #524.
Scope: The kitchen benchtop lights were offline. Restore them and stop it recurring.

## Actions performed

- Observed prior AI sync marker `spruce-tinsel-bauble-8142` (commit 6d7de96, AB#523), then selected a new unused marker and word family.
- Diagnosis (read-only): `light.light_kitchen_benchtop_1` and `_2` (Aqara E27 RGB bulbs, Zigbee2MQTT) were unavailable for the whole 10-day recorder window, so the `light.kitchen_benchtop` group was unavailable too. The Zigbee mesh was healthy: other Z2M devices were reporting every few seconds. The bulbs sit behind the Shelly Plus 1PM `switch_benchlight_kitchen` in detached mode. Its relay `switch.kitchen_benchlight` was `off` at 0 W, with no logbook change in 14 days. It was already off at the start of the 10-day history (18 Nov). Its only state changes since were two brief `unavailable` blips (24 Nov 03:52 and 28 Nov 03:45), and it came back `off` each time. The rocker (`binary_sensor.kitchen_benchlight_input`) only drives the existing automation 1770030660080, which toggles the bulbs and never the relay.
- Live action (requested by Rich to fix the outage): `switch.turn_on` on `switch.kitchen_benchlight`. Both bulbs rejoined within about a minute. The group read back `off` (available) and relay power was about 1.1 W.
- Live (requested): created automation 1795835203173, "Kitchen bench light - keep Shelly relay on" (`automation.kitchen_bench_light_keep_shelly_relay_on`), via the HA config API, in the same category as 1770030660080. It runs `switch.turn_on` on the relay when the relay is `off` for 5 s, or at HA start if it is off.
- Repo: appended the same automation block to `config/automations.yaml`, byte-identical to the live block.

## Addendum (13:20 AEST): root cause revisited

- The power-cut theory is ruled out. Shelly local RPC (192.168.1.49, read-only) shows `Switch.GetConfig` `initial_state: "on"` (power-on default already ON, so no change needed). `Sys.GetStatus` uptime is 733 h (about 30.5 days), so there has been no reboot or power loss since about 29 Oct. The 24/28 Nov `unavailable` blips were only HA's connection to the device dropping. The relay was switched off by a command.
- Shelly side: no scripts. One schedule only (nightly `Shelly.Update` stable firmware check, origin `shelly_service`).
- HA side: no automation, script or package turns off or toggles `switch.kitchen_benchlight`, and no area-targeted kitchen turn-off exists. Only `light.kitchen_benchtop` is targeted. HomeKit bridges do not include the switch.
- Probable vector: `switch.kitchen_benchlight` was exposed to Assist (`conversation`) and inherits area Kitchen from its device. An Assist request such as "turn off the kitchen" would cut the relay. Other possibilities are manual use of the HA UI or the Shelly app. None of these is confirmed: nothing in the recorder covers when it happened.
- Live (registry, not repo-tracked): set Assist exposure for `switch.kitchen_benchlight` to false. `light.kitchen_benchtop` remains exposed to Assist, so voice control of the lights is unchanged. The keep-on automation remains the backstop for any other source.

## Addendum: laundry door orphans removed (requested by Rich)

- `light.laundry_door` had platform `switch`, no config entry and no device, and its unique_id matched the Z2M `switch.laundry_door_light`. It was a leftover "switch as light" wrapper from 2026-06-03 that is no longer defined anywhere, and it was still exposed to Assist. `binary_sensor.laundry_door_recent_activity` and `..._60s` were template sensors whose definitions are gone. All three were permanently `unavailable`. Live automations, dashboards, scenes, scripts and HomeKit filters did not reference them; only `backups_pinned_audit/` copies from 2026-06-06 did.
- Live (registry, not repo-tracked): removed all three from the entity registry. Each now reads back 404. `switch.laundry_door_light` is unaffected (`off`) and stays exposed to Assist.

## Files touched

Repo: `config/automations.yaml` (+26 lines, one new automation), this log.
Live: `/config/automations.yaml` (written by HA's config API), entity registry (Assist exposure of `switch.kitchen_benchlight`; removal of three orphaned laundry door entities), and this log mirrored to `/config/docs/session_logs/`. The live `/config` tree has substantial unrelated, uncommitted drift from the repo. It was not touched or reconciled here.

## Validation evidence

- HA accepted the automation with no best-practice warnings. The entity was registered, `on`.
- Repo `config/automations.yaml` parses with `yaml.safe_load`: 87 automations, no duplicate ids.
- The repo diff's added lines equal the live block (`diff`: identical).
- Bulbs available after the relay turned on (state read back `off`, not `unavailable`).
- The keep-on automation has not fired yet, because the relay has been on since the manual fix.

Outcome: **PASS_WITH_NOTES**. Live fix and automation are in place. Repo change committed on `work-item/524-kitchen-relay-keepalive` and opened as a PR for review. Live already matches the PR.

Recovery note: the first attempt to create the Work Item was blocked by the agent permission classifier. Rich approved it, and #524 was created.

## Next actions

- Review and complete the PR. A squash message must keep `AI-WRITE-SYNC: pantry-bulbul-trellis-5862`.
- If the relay goes off again, check the Shelly app/cloud and Assist history to identify the source.
- Consider adding other detached-mode Shellys that front smart bulbs to the keep-on automation.
