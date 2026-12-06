# Session Log - Zigbee Live Health Check

## Timestamp (AEST)

2026-06-26 18:21:39 AEST

## Host / Context

- Local workspace: `/Users/rich/Documents/New project`
- Remote Home Assistant host: `ha`

## Scope

Read-only live inspection of current Zigbee and Zigbee2MQTT health after the
user reported issues with some Zigbee devices.

## Actions Performed

- Re-read the local session log protocol and recent Zigbee session logs.
- Confirmed the remote session log directory exists.
- Checked current HA host time.
- Inspected the live Zigbee2MQTT data directory, rolling logs, `state.json`,
  `database.db`, and live `configuration.yaml`.
- Mapped Zigbee IEEE addresses to friendly names from the live Zigbee2MQTT
  device config.
- Calculated stale devices from `database.db` based on `lastSeen`.
- Checked current weak live links from `state.json` based on low
  `linkquality`.
- Confirmed the coordinator TCP endpoint configured in Zigbee2MQTT is
  `tcp://192.168.1.10:7638`.
- Tested reachability from the HA host to `192.168.1.10` and to TCP port
  `7638`.
- Checked Docker container status for the Zigbee2MQTT add-on.

## Files Touched

Remote:

- `/config/docs/session_logs/20260626_182139_aest__session_log__zigbee_live_health_check.md`

Local:

- `docs/session_logs/_mirror_from_ha/20260626_182139_aest__session_log__zigbee_live_health_check.md`

## Validation Evidence

- Remote session log path exists and is readable.
- Zigbee2MQTT container state:
  - `addon_45df7312_zigbee2mqtt Exited (1) 7 minutes ago`
- Latest Zigbee2MQTT startup failure from
  `/homeassistant/zigbee2mqtt/log/2026-06-26.18-12-35/log.log`:
  - opened TCP socket to `192.168.1.10:7638`
  - socket connected and ready
  - then failed during adapter startup with:
    `Error: Failed to connect to the adapter (Error: SRSP - SYS - ping after 6000ms)`
- Additional failure sample:
  - `/homeassistant/zigbee2mqtt/log/2026-06-26.18-12-10/log.log` includes
    `Socket error Error: read ECONNRESET`
- Current configured adapter:
  - `serial.port: tcp://192.168.1.10:7638`
  - `serial.adapter: zstack`
- Coordinator network checks from HA host:
  - `ping 192.168.1.10`: success, 0% packet loss
  - `nc -vz 192.168.1.10 7638`: port open
- Zigbee2MQTT live state files are stale:
  - `/homeassistant/zigbee2mqtt/state.json` last updated `2026-06-26 18:04:07 +1000`
  - `/homeassistant/zigbee2mqtt/database.db` last updated `2026-06-26 18:04:13 +1000`
- Devices unseen for 24h or more:
  - `laundry_fan` about `92.4h`
  - `sensor_door_backyard_gate` about `563.0h`
  - `button_garage_left` about `539.7h`
  - `sensor_env_bedroom_lucia` about `538.9h`
  - `sensor_env_bathroom_ensuite` about `538.9h`
  - `sensor_env_bathroom_lucia` about `538.8h`
  - `sensor_env_office` about `538.9h`
  - `sensor_env_office_2` about `538.8h`
- Weak live links from the last available state snapshot:
  - `button_garage_left` LQI `18`
  - `sensor_env_bedroom_lucia` LQI `18`
  - `sensor_env_office_2` LQI `18`
  - `blind.office` LQI `21`
  - `sensor_door_backyard_gate` LQI `25`

## Command Failures And Recovery

1. The previously used local HA skill path no longer existed. Recovery:
   continued using the repository protocol docs and recent mirrored Zigbee
   session logs.
2. `sudo docker ps ... | grep zigbee2mqtt` initially returned no row because
   the container was already down. Recovery: reran with `docker ps -a`.
3. An early log probe targeted `/homeassistant/zigbee2mqtt/log/current`, which
   does not exist in the current log layout. Recovery: inspected the rolling
   per-run log directories under `/homeassistant/zigbee2mqtt/log/`.
4. Two inline Python summaries failed with quoting-related `NameError`
   mistakes. Recovery: reran with simpler `format()` output.
5. Supervisor CLI app inspection returned `unauthorized: missing or invalid API token`.
   Recovery: used Docker state, Zigbee2MQTT on-disk logs, and live config/state
   files instead.

## Outcome

PASS_WITH_NOTES

The primary live issue is that Zigbee2MQTT is currently down, not merely that
some devices are weak. The add-on is exiting during adapter startup even
though the coordinator host and TCP port remain reachable. There are also
several long-stale or weak devices underneath that broader outage.

## Next Actions

1. Restore Zigbee2MQTT service first by investigating the SLZB/ZStack adapter
   endpoint at `192.168.1.10:7638`.
2. After the add-on is back up, re-check whether `laundry_fan` and the long-
   stale Xiaomi devices recover or remain offline.
3. If the coordinator remains reachable but Zigbee2MQTT still fails handshake,
   inspect the SLZB adapter itself for a hung serial bridge or recent reboot.
