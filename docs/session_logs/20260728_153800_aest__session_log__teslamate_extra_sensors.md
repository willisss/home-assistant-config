# Session Log — Wire in 16 un-mined TeslaMate MQTT topics as HA entities

1. **Timestamp (AEST):** see filename (20260728_153800)
2. **Host/context:** MacBook -> ssh `hassio@192.168.1.9` (sudo) + supervisor-proxy REST + raw `mosquitto_sub` probe. Requested by Rich, following on from the 32A-circuit voltage-sag question: wire in `charger_voltage` (already existed, see Diagnosis) and, separately, "get all of them" from a table of un-mined TeslaMate topics presented for selection.
3. **Scope:** new package `config/packages/teslamate_extra_sensors.yaml`. Purely additive — no existing entity, automation, or decision path touched.

## Diagnosis

`sensor.eva_teslamate_charger_voltage` already existed (part of the original 17 Jul 26-sensor TeslaMate wire-in via TeslaMate's own HA MQTT discovery) — nothing to build there. But it read `unknown` live and showed **zero state changes across the car's entire ~90-minute charging session earlier today** (recorder query, 12:30-14:32), while `charger_power`/`charger_actual_current` updated constantly in the same window. Raw `mosquitto_sub -t 'teslamate/teslamate/cars/1/#'` confirmed the retained value is a bare `2`.

Web search turned up multiple TeslaMate GitHub issues (#700, #776, #827) confirming **`charger_voltage = 2` is a known TeslaMate/Tesla-API placeholder** that appears during DC/Supercharger reads or other transitional charge-state snapshots, paired with `charger_power=0`/`charger_actual_current=0` — not a real measurement. Today's session was governed by the (pre-32A-fix) 0-12A rapid modulation control law, re-commanding current every 5-30s — plausibly keeping the charge session in a near-constant transitional state, which would explain why a real voltage reading was never captured. Not confirmed root cause, but consistent with the documented behaviour. **Practical implication: answering the original voltage-sag question needs a SUSTAINED steady-current session (not modulated), since the placeholder appears to correlate with transitional reads.**

Separately, cross-referenced the full raw topic list (66 topics dumped live) against the entity registry's 26 already-wired `eva_teslamate_*` entities to find genuinely un-mined ones. Presented Rich a ranked table; **also caught a stale memory claim ("no `healthy` topic exists")** — it does, `healthy=true`, just never in the auto-discovered set.

## What changed

New package `teslamate_extra_sensors.yaml`, hand-authored `mqtt:` platform entities (TeslaMate's own discovery only covers ~26 of ~64 topics; these are plain scalar MQTT payloads, no JSON parsing needed except a `nil`→`none` cleanup on one field):

- **Sensors (10):** `charge_energy_added`, `since` (device_class timestamp), `tpms_pressure_{fl,fr,rl,rr}`, `outside_temp`, `rated_battery_range` *(km, entity_id has no `_km` suffix — HA slugifies from the friendly name, which doesn't include the unit)*, `ideal_battery_range` (same), `active_route_destination` (value_template maps TeslaMate's literal `"nil"` string to `"none"`).
- **Binary sensors (6):** `healthy`, `charge_port_door_open`, `tpms_soft_warning_{fl,fr,rl,rr}`.
- Deliberately excluded the raw `active_route` JSON blob (inconsistent shape — `{"error":...}` when idle, presumably different when set — `active_route_destination` alone is the stable, useful piece) and all door-by-door/window/sentry/odometer/trim/colour/wheel metadata (no Brain4 relevance).
- No availability/freshness gating built into these entities themselves — consistent with the existing 26 discovery-created ones, which are also raw passthroughs. Per the established RETAINED-MQTT TRAP lesson, any future DECISION-making consumer must gate on `binary_sensor.teslamate_running` itself, same as `ev_soc_fused` etc. already do.

## Files touched

- Remote: new file `/config/packages/teslamate_extra_sensors.yaml` (no backup needed — new file, nothing to preserve).
- Local repo: not yet synced down as of this log (will run `sync-ha-down.sh` after).

## Validation evidence

- Parsed cleanly with the local `!include`-tolerant pyyaml loader before deploy; confirmed 10 sensors + 6 binary_sensors, all 16 `unique_id`s distinct.
- Deployed via `sudo tee`; md5 verified identical between local edited copy and live box copy.
- `homeassistant/check_config` returned cleanly (`[]`); `mqtt/reload` returned cleanly and was sufficient to pick up the brand-new package file (no core restart needed).
- `docker logs --since 5m` grepped for error/warn/invalid: only pre-existing unrelated `watchman` custom-component noise (dashboard-reference audit warnings, nothing about this package).
- All 16 entities read live and populated with values matching the raw MQTT dump within the same few minutes: `charge_energy_added=1.14`, `outside_temp=23.5`, `tpms_pressure_fl/fr/rl/rr=2.95/3.05/2.975/3.05`, `rated/ideal_battery_range=235.45`, `since=2026-07-28T05:26:20+00:00` (a real, valid timestamp state), `active_route_destination=none`, `healthy=on`, `charge_port_door_open=off`, all 4 `tpms_soft_warning_*=off`.
- One naming surprise caught immediately by re-checking rather than assuming: `rated_battery_range`/`ideal_battery_range` entity_ids came out **without** the `_km` suffix I expected (HA slugifies from the friendly name text, which has no unit in it) — confirmed via entity registry grep, not guessed.

## Outcome

`PASS`. All 16 entities live, populated, zero errors. Purely additive — no existing decision path touched.

## Next actions

- If the voltage-sag question from earlier still needs answering: run a SUSTAINED steady-current charge (e.g. hold one fixed amperage for several minutes via Force Charge or a manual set that Brain4 won't immediately re-modulate) and check `sensor.eva_teslamate_charger_voltage` then — today's rapid-modulation session never gave it a chance to report a real number.
- Repo commit intentionally left for Rich to request explicitly, per repo convention.
