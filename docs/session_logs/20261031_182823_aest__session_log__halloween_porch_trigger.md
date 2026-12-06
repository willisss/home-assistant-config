# Halloween front porch trigger

AI-WRITE-SYNC: porch-cedar-lantern-1049

- Timestamp: 2026-10-31 18:28:23 AEST
- Host/context: Home Assistant host `ha`, live `/config`, and ADO branch `halloween-front-porch-trigger` based on remote `main` at `05b7306`.
- Scope: Start `script.spooky_lightning_flash` when the Front Porch Light Shelly switch changes from `off` to `on`.
- Baseline: Live `switch.frontdoor_light` was `off`; the entity registry identifies it as Front Porch Light. No existing live automation referenced the switch. Live automations SHA-256 before deployment was `acc0484eebfb99461c2dce4215d67c4863c76623f2428f46e50352eec183ab49`.
- Actions: Appended one automation with ID `halloween_front_porch_trigger`, explicit `off` to `on` state trigger, and `script.turn_on` action. Staged the complete live file, checked its checksum, saved a rollback copy, replaced the live file, checked Home Assistant configuration, and reloaded automations. No physical device was operated.
- Files touched: `/config/automations.yaml`; `config/automations.yaml` in the ADO worktree; this session log in `config/docs/session_logs/` and its live mirror `/config/docs/session_logs/`. Rollback copy: `/tmp/ha_automations_before_porch_20261031.yaml` on the HA host.
- Validation: Candidate YAML parsed as 87 automations with unique IDs and a single appended stanza. `ha core check` completed successfully. `automation.reload` returned `[]`. Home Assistant reported `automation.halloween_when_front_porch_light_turns_on` as `on` with ID `halloween_front_porch_trigger` and no `last_triggered` value. Live automations SHA-256 after deployment is `03b1a8c08f85e6dc22c412d8de4d53f5a8de2b4c37c7324cc570a13817d32d8e`.
- Outcome: PASS_WITH_NOTES. The automation is loaded and enabled. The switch was not toggled, so the end-to-end trigger was not physically tested. The ADO source already differed from live in other automations; only this new stanza was added to the branch. The earlier live script repairs also await ADO reconciliation.
- Rollback: Restore `/tmp/ha_automations_before_porch_20261031.yaml` over `/config/automations.yaml` with mode 600, run `ha core check`, and reload automations.
- Next actions: Link this change to an Azure Boards work item and open an ADO PR; reconcile existing live versus ADO automation and script drift separately before merging or deploying from Git.
