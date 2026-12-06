# Zigbee2MQTT Deep Audit - 2026-05-31

## Scope

Read-only audit of the live Home Assistant Zigbee stack, including the
Zigbee2MQTT App, MQTT integration, coordinator configuration, mesh database,
recent Zigbee2MQTT logs, selected Home Assistant states, entity registry
consistency, and Zigbee-driven automation patterns.

No runtime configuration was changed.

## Executive Summary

The Zigbee mesh is broadly healthy. Home Assistant is using one coherent
Zigbee stack: Zigbee2MQTT over the Mosquitto MQTT broker. ZHA is not configured.
The Zigbee2MQTT App is running normally, the MQTT bridge is connected, the
coordinator backup is current, all paired devices completed interviews, and the
mesh has a useful mains-powered router backbone.

The immediate work is small and concrete:

1. Replace the battery in `button.bedroom.master.amy`, then wake and test it.
2. Investigate `laundry.fan`, which has been silent for about 27 hours.
3. Decide whether the ensuite environment sensor is retired. It has been silent
   for about 329 days and its Home Assistant temperature and humidity states are
   `unknown`.

The best near-term improvement is to enable Zigbee2MQTT device availability
checks in a controlled maintenance window. This would stop retained MQTT state
from making an offline device such as `laundry.fan` look merely `off`.

## Live Inventory

- Home Assistant ZHA entries: `0`
- MQTT integrations: `1`, loaded Mosquitto broker
- Zigbee2MQTT App: `2.10.1-1`, started, watchdog enabled, auto-update enabled
- Zigbee2MQTT bridge connection: `on`
- Zigbee2MQTT bridge version: `2.10.1`
- Zigbee devices in mesh database: `40` including coordinator
- Configured Zigbee devices: `39`
- Device types: `1` coordinator, `20` routers, `19` end devices
- Incomplete interviews: none
- Zigbee channel: `11`
- Coordinator adapter family: `zstack`
- Coordinator backup: present and current as of `2026-05-30T21:02:36.375Z`

## Immediate Findings

| Priority | Device | Evidence | Action |
| --- | --- | --- | --- |
| High | `button.bedroom.master.amy` | Battery `6%`; silent for about `178h` | Replace battery, press button, verify automation |
| High | `laundry.fan` | Router silent for about `27h`; last LQI `14`; HA retained state still shows `off` | Confirm mains power, power-cycle if expected online, then verify reports |
| Medium | `sensor.env.bathroom.ensuite` | Silent for about `7902h`; HA temperature and humidity are `unknown` | Replace battery and re-pair, or remove if retired |
| Medium | `sensor.env.office` | Battery `23%`; LQI `21` | Schedule battery replacement and observe |
| Low | `button.bedroom.master.rich` | Two OTA response `MAC_NO_ACK` errors in seven days; battery `43%` | Wake/test after other work; monitor only unless control is unreliable |

The newly paired garage radar interviewed successfully and is reporting with a
strong link.

## Radio And Topology Notes

The router backbone is healthy in size, but some links are weak:

- `light.kitchen.benchtop.1`: last LQI `0`, but still reporting live
- `laundry.fan`: last LQI `14`
- `router.zigbee.diningroom`: last LQI `14`
- `button.dining`: last LQI `21`
- `light.office.reading`: last LQI `21`
- `sensor.env.office`: last LQI `21`

Network-map requests produced routing-table errors for several Tuya routers:
`siren_home.alarm`, `laundry.fan`, `laundry.door.light`, and
`sensor.garage_presence_radar`. These errors occurred during topology-map
diagnostics and do not, by themselves, mean the devices are offline. The stale
`laundry.fan` evidence is separate and should be investigated.

Zigbee2MQTT is using channel `11`. Before changing any Zigbee channel, inspect
the UniFi 2.4 GHz channel plan. Zigbee channel changes can require devices to
wake or be re-paired. Prefer physical improvements first: keep the coordinator
away from the HA box and other radios using a shielded USB extension, inspect
the dining repeater placement, and add or relocate a good mains-powered router
where weak links cluster.

## Configuration Improvements

### 1. Enable Device Availability

Zigbee2MQTT device availability is currently not configured, and its documented
default is disabled. Enable it during a maintenance window after backing up the
configuration. Start with documented defaults and observe coordinator load.

This is the highest-value improvement because active devices that stop checking
in can be marked offline instead of continuing to present stale retained state
in Home Assistant.

Reference:
[Zigbee2MQTT Device Availability](https://www.zigbee2mqtt.io/guide/configuration/device-availability.html)

### 2. Pin The Coordinator To Its Stable USB Path

The configured serial path is `/dev/ttyUSB0`. The HA host also exposes the
stable path:

`/dev/serial/by-id/usb-1a86_USB_Serial-if00-port0`

Change to the `/dev/serial/by-id/` path in a maintenance window, then restart and
validate the Zigbee2MQTT App. This avoids coordinator path changes after USB
re-enumeration or host reboot.

Reference:
[Zigbee2MQTT Adapter Settings](https://www.zigbee2mqtt.io/guide/configuration/adapter-settings.html)

### 3. Tighten Sensitive File Permissions Carefully

The Zigbee2MQTT configuration and coordinator backup files are mode `644`.
They contain mesh material and should be treated as sensitive. Reduce
permissions after confirming the App's runtime user and validate a Zigbee2MQTT
restart immediately afterward. This is defense in depth; access paths such as
Home Assistant file editors and Samba still need their own controls.

### 4. Clean Up Low-Risk Residue

There are old `database.db.tmp.*` files in `/config/zigbee2mqtt/`. Remove them
only after a fresh backup and validation. This is housekeeping, not an outage
risk.

## Home Assistant Registry Cleanup

Several disabled diagnostic entities retain legacy or swapped names:

- `sensor.laundry_door_light_linkquality` belongs to `laundry.fan`
- `sensor.laundry_fan_linkquality` belongs to `laundry.door.light`
- `sensor.sensor_env_office_2_linkquality` belongs to a device currently named
  `sensor.env.living_room`
- backyard gate diagnostics still use `sensor.sensor_door_spare_*`

These are mostly cosmetic because link-quality diagnostics are disabled by
default. Normalize them surgically after confirming physical locations. The
office/living-room mismatch needs confirmation before editing.

Assign missing Home Assistant areas where useful, especially for the dining
repeater, kitchen lights, backyard gate, laundry fan, siren, and living-room
motion sensor.

For a compact health dashboard, selectively enable:

- Zigbee2MQTT bridge restart-required diagnostic
- Zigbee2MQTT coordinator-version diagnostic
- Link-quality diagnostics for the coordinator path and weak routers
- Low-battery and offline-device visibility after availability is enabled

## Automation Pattern Review

Zigbee2MQTT-discovered MQTT device triggers for buttons are appropriate.
Keep those triggers.

Some ordinary light, cover, and alarm actions still target Home Assistant
`device_id` values. Migrate those actions and regular state conditions to stable
`entity_id` values in small batches with a consumer sweep and live test after
each batch. This reduces breakage after a device is re-paired.

Known cleanup candidates include Amy's bedroom button action, Lucia's bedroom
light action, the garage roller-door actions and conditions, and alarm actions.

## Recommended Sequence

1. Replace Amy button battery and test.
2. Restore or retire `laundry.fan`.
3. Restore or remove the ensuite environment sensor.
4. Back up Zigbee2MQTT and enable availability checks.
5. Move the coordinator path from `/dev/ttyUSB0` to `/dev/serial/by-id/...`.
6. Review UniFi 2.4 GHz channels and coordinator placement before changing the
   Zigbee channel.
7. Normalize entity names, areas, and selected diagnostics.
8. Refactor regular automation actions from `device_id` to stable `entity_id`
   targets in tested batches.

## Maintenance Update - 2026-05-31 17:38 AEST

Completed the first controlled hardening change:

- Enabled Zigbee2MQTT device availability with documented defaults.
- Changed the coordinator serial path from `/dev/ttyUSB0` to:
  `/dev/serial/by-id/usb-1a86_USB_Serial-if00-port0`
- Created rollback backup:
  `/config/zigbee2mqtt/configuration.yaml.bak.20260531_173607_aest.pre_availability_byid`
- Restarted only the Zigbee2MQTT App container and verified normal recovery.

Post-restart evidence:

- Zigbee2MQTT App container: running
- Zigbee2MQTT bridge connection: `on`
- Coordinator startup: successful using `ZStack3x0`
- MQTT connection: successful
- Zigbee2MQTT startup: successful
- Unexpected filtered post-restart errors: none
- Garage radar: online and reporting
- `laundry.fan`: recovered to online after an availability ping
- `laundry.door.light`: recovered to online after an availability ping
- `sensor.env.bathroom.ensuite`: correctly exposed as unavailable
- `button.bedroom.master.amy`: correctly exposed as unavailable

The two Tuya plugs reported `WRITE_ONLY` when Zigbee2MQTT attempted its optional
post-reconnect state read. Both plugs subsequently published online
availability, so this is a device behavior note rather than a failed
maintenance result.

The availability work is complete. The remaining immediate actions are to
replace Amy's button battery and restore or retire the stale ensuite sensor.

## Amy Button Battery Update - 2026-05-31 18:21 AEST

Amy's bedroom button battery has been replaced. The device is operationally
recovered:

- Published online availability at `2026-05-31 17:59:21 AEST`
- Announced successfully to Zigbee2MQTT
- Emitted valid `hold` and `single` button actions
- Completed a successful device interview at `2026-05-31 18:19:14 AEST`
- Database interview state: complete

The Home Assistant battery sensor still displays `6%`. Zigbee2MQTT documents
for this SmartThings button that a refreshed battery percentage can take up to
24 hours to be reported. Treat the displayed percentage as pending telemetry
refresh and recheck tomorrow.

The remaining immediate device action is to restore or retire the stale ensuite
environment sensor.

## Official References

- [Device Availability](https://www.zigbee2mqtt.io/guide/configuration/device-availability.html)
- [Adapter Settings](https://www.zigbee2mqtt.io/guide/configuration/adapter-settings.html)
- [Improve Network Range And Stability](https://www.zigbee2mqtt.io/advanced/zigbee/02_improve_network_range_and_stability.html)
- [Devices And Groups](https://www.zigbee2mqtt.io/guide/configuration/devices-groups.html)
