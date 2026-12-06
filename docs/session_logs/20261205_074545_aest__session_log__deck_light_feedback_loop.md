# Session log: deck + Cornford gate light feedback loop (AB#525)

AI-WRITE-SYNC: lantern-possum-gable-3917

- **Timestamp (AEST):** 2026-12-05 07:45:45
- **Previous marker observed:** pantry-bulbul-trellis-5862 (20261128_131013_aest__session_log__kitchen_relay_keepalive.md)
- **Host/context:** Claude Code in the HA SSH app container. Live /config edited through ha-mcp and the file editor. Repo worktree on the NUC at ~/projects/ha-ado-deck-loop, branch work-item/525-deck-light-feedback-loop from origin/main.
- **Work item:** AB#525 (Bug)

## Scope
Amy reported that lights turned on "randomly" on the night of 2026-12-04/05. Rich confirmed these were the deck lights and the Cornford gate light.

## Findings
- `automation.pm_mirror_deck_gated` turned `switch.deck_lights` on at 19:15, 22:11, 22:12, 22:45, 22:54, 23:15 and 23:45. Each time, `sensor.pm_deck_proposed_state` had gone to ON because `binary_sensor.pm_presence_backyard` was on.
- `binary_sensor.backyard_person_occupancy` changed state 205 times between 19:00 and 07:40. Most detections lasted 1-10 s; some around 03:30 lasted 20 s-5 min. The presence model treated each blip as someone in the backyard.
- `automation.deck_light_switch_toggle` (id 1774162511920) used a device trigger on any deck ON. Every automated ON therefore also turned on `switch.cornford_gate_light` and set `input_boolean.kitchen_outdoor_lights_hold`.
- That hold put the proposed state into HOLD, which skips the quiet-period auto-off and the 90-minute cap. The lights stayed on until someone turned them off in HomeKit. That happened 6 times; after the 23:45 re-light they stayed on until 07:33.
- `light.*` entities had no unexplained turn-ons. Unrelated events: HA restarted at 20:46. The Zigbee adapter TCP connection reset at 21:27:36, and Z2M restarted.

## Actions
1. `automation.deck_light_switch_toggle`: changed the device triggers to entity state triggers on `switch.deck_lights` (off->on with id ON, on->off with id OFF). The ON branch now also requires `{{ trigger.to_state.context.parent_id is none }}`, so only manual turn-ons (wall switch, HomeKit, UI) set the hold and turn on the gate light. The OFF branch is unchanged. Updated through ha-mcp `ha_config_set_automation`, which writes /config/automations.yaml.
2. `config/packages/presence_model.yaml`: added `delay_on: 8 s` to "PM Presence - Backyard". The only consumers are the PM deck templates.

## Files touched
- Live: /config/automations.yaml (deck toggle block only), /config/packages/presence_model.yaml (backyard sensor block only), this log.
- Repo: config/automations.yaml, config/packages/presence_model.yaml, config/docs/session_logs/<this log>.
- Pre-change backups (scratchpad): automations.yaml.pre_ab525, presence_model.yaml.pre_ab525.

## Validation
- `homeassistant.check_config`: no errors. Package YAML parses.
- `template.reload` succeeded. `binary_sensor.pm_presence_backyard` = off and `sensor.pm_deck_proposed_state` = ON_QUIET_WINDOW after the reload, both normal.
- Automation reloaded and on. Its config was read back from automations.yaml.
- Context check: the state written by the HomeKit turn-off has parent_id None (counts as manual). The hold change made by the toggle automation has parent_id set (would be ignored). The logic holds.
- The repo YAML for both files parses. The diff is limited to the two blocks.
- Not yet observed: a night with real backyard blips. Check the deck switch logbook tomorrow morning.

## Outcome
PASS_WITH_NOTES: deployed live. The repo PR still needs Rich's approval. Live and repo main still differ outside these blocks; that drift predates this change and was left alone.

## Rollback
Restore the deck toggle block from automations.yaml.pre_ab525 (device triggers, no context condition) and remove the `delay_on` block. Then reload automations and templates.

## Next actions
- Rich: approve the PR in ADO; Claude then completes it (squash with marker).
- Check the deck and Cornford switch logbooks after tonight.
- Separate issue: the backyard camera's false person detections. Tune Frigate (zone, minimum area or score) if the blips continue.
- Separate issue: the Zigbee adapter TCP reset (21:27:36 on 2026-12-04).
