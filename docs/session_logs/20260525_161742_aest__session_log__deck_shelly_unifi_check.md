# Session Log

- Timestamp (AEST): 2026-05-25 16:17:42 AEST
- Host/context: Local workspace `/Users/rich/Documents/New project`; live Home Assistant / UniFi audit via `ssh ha`
- Scope: Check whether the deck Shelly likely lost its DHCP lease or changed IP after reboot by inspecting UniFi-related data exposed in Home Assistant.

## Actions performed
- Re-ran session sync checklist sections A-D successfully.
- Captured the Brain4 baseline spot-check; Brain4 was healthy and no remediation was needed.
- Searched HA storage for the deck Shelly MAC `b0:b2:1c:10:0c:fc` and IP `192.168.1.44`.
- Inspected the Shelly entity/device registry entries for the deck device.
- Inspected HA’s `unifi_data` cache.
- Identified the UniFi client tracker entity for the deck Shelly: `device_tracker.p1pm_deck_light`.
- Checked restore-state for UniFi and Shelly deck entities.
- Re-reviewed recent HA logs for deck-Shelly fetch failures.

## Files touched
- Remote:
  - `/config/docs/session_logs/20260525_161742_aest__session_log__deck_shelly_unifi_check.md`
- Local:
  - none

## Validation evidence
- HA still has the Shelly device registered as:
  - `switch_lights_deck`
  - `Shelly Plus 1PM`
  - configuration URL `http://192.168.1.44:80`
- HA’s `unifi_data` cache still lists MAC `b0:b2:1c:10:0c:fc` under `wireless_clients`.
- HA has a UniFi diagnostic tracker entity for that MAC:
  - `device_tracker.p1pm_deck_light`
  - unique ID `default-b0:b2:1c:10:0c:fc`
- No current restore-state row was present for `device_tracker.p1pm_deck_light` or `switch.deck_lights` during the check.
- No alternate IP for the MAC was exposed in HA storage.
- Recent HA logs still only showed failures against `192.168.1.44`, not a new address.

## Outcome
- PASS_WITH_NOTES

## Next actions
- From the HA side, there is no evidence yet that the deck Shelly simply moved to a different IP.
- The best interpretation is: UniFi still knows the MAC as a wireless client, but HA does not currently have a live client state or an updated address for it.
- Next best checks are on the UniFi controller directly: inspect the client list for MAC `b0:b2:1c:10:0c:fc`, current IP, and last-seen time.
- If you find a new IP in UniFi, we can confirm whether the Shelly integration is pinned to the stale address and recover from there.
