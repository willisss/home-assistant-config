# Session log — Task 486 profile v2 (shadow), Phase B cutover prepared; Task 481 boundary-flap root cause

- **Timestamp:** 2026-11-16 13:26 AEST (backup files carry the label _1340)
- **AI-WRITE-SYNC:** umber-wren-sextant-3317 (previous observed: slate-ibis-winch-2741)
- **Work Items:** Azure Boards Task #486 and Task #481 (User Story #479, Feature #478)
- **Instruction:** Rich, in session: "progress where we can".
- **Host/context:** Claude Code on Rich's Mac, LAN. command_line reload only; no Core restart, no template
  reload, no actuator, helper or live-decision change.
- **Lane:** Experiment (shadow script + package comment/attributes). Two production patches PREPARED ONLY.

## 1. Residual-draw profile version 2 (deployed to shadow)

Problem: version 1 excluded every night with a Force Charge or an evening sale. After cutover most evenings
will contain a sale, so within about a week the profile would fall below 3 nights and the floor would drop
back to the live overnight model, which under-read 12-14 Nov by 4-5 kWh.

Version 2 measures every night: draw = max(house load − PV − EV charging, summed to dawn; SoC drop net of
Force Discharge export). SoC term is dropped for a slot when a Force Charge falls before dawn or the car took
more than 0.5 kWh. Verified `sensor.fox_load_power` keeps reading the house load when the grid supplies it
(16 Nov 06:21 Force Charge: 1.1 kW load, 11 kW import), so the load term is not censored when the battery
empties. EV from `sensor.eva_teslamate_charger_power` (up to 7 kW on 3, 4, 5, 8 Nov evenings).

Offline harness (recorder extract 3-16 Nov) and live output identical. Nights used 9-15 Nov, none excluded.

| Slot | v1 p75 / median kWh | v2 p75 / median kWh |
|---|---|---|
| 17:00 | 11.5 / 9.4 | 14.1 / 11.8 |
| 19:00 | 8.6 / 7.8 | 9.2 / 8.9 |
| 21:00 | 6.3 / 5.8 | 6.6 / 6.4 |

Effect: shadow floor about +6 pp at 17:00, +1.5 pp at 19:00, versus version 1.

| File | Live md5 after |
|---|---|
| `config/scripts/brain4_residual_draw_profile.py` | b44d0c7cf97360a8b80735da775c97af (root 755) |
| `config/packages/brain4_sell_floor_shadow.yaml` | defa76a8311b28f52057eea98f74b5ca (hassio 600); header comment + `night_detail`, `method` attributes |

Pre-change live md5 matched the repo (8812d49b…, acfe53fc…). Backups on host:
`/config/packages/.brain4_sell_floor_shadow.yaml.bak_20261116_1340`,
`/config/scripts/.brain4_residual_draw_profile.py.bak_20261116_1340`. `check_config` valid twice.

## 2. Phase B cutover prepared (not deployed)

`docs/brain_v4/task486-phase-b-cutover.patch` + `docs/brain_v4/task486-phase-b-cutover-runbook.md`.
Changes `sensor.brain4_sell_floor_soc` (night floor, day-bridge fallback) and
`sensor.brain4_replacement_risk_acceptable` (sell-relative replacement, incumbent fallback).

Finding: the decision record said to change `sensor.brain4_expected_replacement_price`. ARB_BUY also reads
that sensor, and the sell-relative price falls back to the current import price whenever feed-in is low, so
that swap would block ARB_BUY most of the day. The patch changes only the sell-side risk gate.

Dry run through the template API against live states: floor 30 `night_floor`, risk False `sell_relative`
(0.117); with shadow entities missing: floor 30 `day_bridge_fallback`, risk False `incumbent_fallback` (0.140).
Patch base md5 25a2d9bc5ac7bed7b7e4999ebfe8ffc5 (live = repo). Repo file restored after creating the patch.

## 3. Task 481: the 5-minute Force Discharge flicker is a real write (root cause)

15 Nov 17:16-18:05 the decision was RANKED_SELL, but at every Amber 5-minute roll the decision read
SELF_USE for about 5 s (current slot briefly missing from the ranked sell window), then RANKED_SELL again.
Sequence at 17:20:00: apply time tick writes Force Discharge (.064), decision flips to Self Use (.164), apply
writes Self Use (.173), cooldown (live `brain4_mode_change_cooldown_min` = 5) restarts, decision returns to
Force Discharge at 17:20:05 but is blocked until the next roll. Phase-locked: 47 minutes of wanted sale
suppressed, 9 flaps, 18 mode writes. Recorder contexts and `call_service` events confirm both writes came
from `automation.brain4_apply_foxess_mode`.

1-16 Nov: only 15 Nov affected (47 min), 14 Nov 4 min (the 19:50 flap). With the 30 % live floor the lost
sale was about 2.8 kWh (~$0.85). After cutover fuller evenings make it larger.

Prepared, not deployed: `docs/brain_v4/task481-boundary-flap-debounce.patch` (`brain4_apply.yaml`): a
non-safety exit from Force Discharge/Force Charge to Self Use waits 20 s; if the desired mode changes back,
`mode: restart` cancels it. Safety returns are not delayed. Patch base md5 f91bd203b36c2e68ffae5c8854787bd2.

## Rollback

Shadow: restore the two `.bak_20261116_1340` files and reload command_line entities. Patches: not applied.

## Next actions

- Observe the 16 Nov evening with profile v2 (feed-in forecast 25-33 c 17:00-20:00, import 24-31 c overnight).
- Rich to approve: (a) Phase B cutover per the runbook; (b) the Task 481 debounce. Recommend the debounce
  goes in with or before the cutover, otherwise the new floor will be partly masked by the flap.
