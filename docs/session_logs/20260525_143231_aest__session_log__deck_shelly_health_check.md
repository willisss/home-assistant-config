# Session Log

- Timestamp (AEST): 2026-05-25 14:32:31 AEST
- Host/context: Local workspace `/Users/rich/Documents/New project`; live Home Assistant audit via `ssh ha`
- Scope: Check whether the back deck Shelly (`switch.deck_lights`) is dead/offline.

## Actions performed
- Re-ran session sync checklist sections A-D successfully.
- Recorded the Brain4 baseline note for this session: snapshot entities were `unknown` while controller remained armed and shadow mode was off; no Brain4 remediation was performed because this session targeted the deck Shelly only.
- Inspected Home Assistant entity/device registry for `switch.deck_lights`.
- Verified the Shelly device mapping for the deck lights:
  - device name by user: `switch_lights_deck`
  - model: `Shelly Plus 1PM`
  - IP / configuration URL: `http://192.168.1.44:80`
  - firmware: `20260311-095847/1.7.5-g9979d16`
- Checked restore-state presence for `switch.deck_lights` and related sibling entities.
- Inspected recent HA logs for the deck Shelly specifically.
- Tested network reachability from the HA host with both ICMP ping and HTTP RPC.

## Files touched
- Remote:
  - `/config/docs/session_logs/20260525_143231_aest__session_log__deck_shelly_health_check.md`
- Local:
  - none

## Validation evidence
- `switch.deck_lights` remains present in the entity registry and attached to Shelly device `B0B21C100CFC`.
- No current restore-state row was present for `switch.deck_lights` during the check.
- HA logs showed fresh deck-specific failures:
  - `Error fetching shellyplus1pm-b0b21c100cfc data`
  - `Invalid Message from host 192.168.1.44:80`
  - `Referenced entities switch.deck_lights are missing or not currently available`
- Direct network checks from the HA host failed:
  - `ping 192.168.1.44` -> 100% packet loss
  - `curl http://192.168.1.44/rpc/Shelly.GetDeviceInfo` -> connection failed

## Outcome
- PASS_WITH_NOTES

## Next actions
- Treat the deck Shelly as offline right now rather than merely switched off.
- Check physical power to the deck Shelly circuit and whether the Shelly still shows any local LED/network presence.
- If power is present, next likely checks are Wi-Fi/network reachability at the deck location and a local Shelly power cycle.
