# Session Log - Outage Hardening: ledger SoC guard, data_fresh gate, inverter watchdog

- Scope: close the three gaps exposed by the 2026-07-17 inverter RS485 outage
  (link broke ~12:54, fully down 15:19-15:43, recovered after the electrician's
  wiring was addressed).

## Context: the outage
The Vircom RS485->Ethernet gateway (192.168.1.200:502) stayed alive and ACCEPTED
TCP, but the inverter never answered modbus — proven by a raw modbus probe from
a clean socket bypassing HA entirely, which also timed out. Not the integration
(foxess_modbus v1.15.0, KH9.9, LAN, healthy), not the network (ping fine), not a
firmware update, not our changes. Physical RS485 fault, consistent with an
electrician re-terminating the connector that day. Note the guide's trap: the
inverter's CT/Meter/485 RJ45 has **pin 3 = EMS 485B, pin 4 = EMS 485A** (B
before A), and a T568A/B re-crimp swaps pins 1<->3.

## Fix 1 — ledger engine: guard the ABSOLUTE SoC reading
`fox_battery_soc` went unavailable -> HA templating coerced soc_kwh to 0.0.
MAX_DELTA correctly ignored the resulting -21 kWh delta, but nothing guarded the
absolute value, so reconcile() scaled every tranche to zero: the ledger was
destroyed and re-seeded, losing the accumulated parcels (incl. a ~free solar
tranche). Added `MIN_VALID_SOC_KWH = 1.0` (the Fox floor keeps the real battery
at 2.8-4 kWh, so anything lower is a dead sensor, not a real state). On an
invalid reading the tick is skipped entirely: no consume, no reconcile, and
last_soc_kwh is NOT advanced — so the next good tick computes its delta against
the last GOOD reading. Records last_skip_reason for diagnosis.
Tests: +9 checks (40 total, all pass) covering ledger-preserved-on-soc-0,
delta-after-outage-uses-last-good-reading, and genuine-low-battery-still-processed.
The original 31 tests never covered "the source sensor dies".

## Fix 2 — data_fresh: availability-only guard on the raw anchor
The hard gate watched `brain4_fast_soc_kwh`, a trigger-template integrator that
self-ticks every 10 s regardless of the inverter — during the outage it held a
FROZEN SoC and never aged out, so the gate said "fresh" for ~24 min and
SAFE_HOLD never fired. `brain4_soc_anchor_fresh` already knew the truth but is
non-blocking by design.
Deliberately did NOT wire soc_anchor_fresh into the gate: it uses a 180-min AGE
window because raw fox_battery_soc is intentionally slow-moving (integer %, only
changes on 1% steps), and blocking on that would cause false SAFE_HOLDs — the
exact thing the original split avoided. Instead added an AVAILABILITY-ONLY check
on `sensor.fox_battery_soc` (no age test): slow-but-present still passes, only
genuine unavailability blocks. Mirrored in stale_entities as
`~inverter_unavailable`.

## Fix 3 — new package: fox_inverter_watchdog.yaml
- command_line `binary_sensor.fox_gateway_reachable` (pings the Vircom, 30 s).
- template `binary_sensor.fox_inverter_modbus_down` (raw SoC unavailable).
  Deliberately NOT brain4_fast_soc_kwh — that is the blind spot above.
- Automation alerts after 5 min down with the DIAGNOSTIC SPLIT:
  gateway unreachable -> network/gateway/power; gateway reachable -> RS485 or
  inverter (the 17 Jul signature). Recovery notification + audit trail
  (input_datetime/input_text), matching the zigbee_watchdog convention.
- ALERT-ONLY by design: unlike zigbee_watchdog there is nothing on the HA side
  to restart; reloading foxess_modbus does not help (proven by the raw probe).
- Self-review caught a flaw: the `recovered` trigger has no `for:`, so it would
  push "inverter back" after any brief blip with no preceding alert. Added a
  condition requiring a prior `offline_alert`.

## Validation (live, by simulating the exact fault)
Forced `fox_battery_soc` unavailable with the gateway still reachable:
- `data_fresh = False` (was True for 24 min in the real outage),
  stale_entities `['sensor.fox_battery_soc~inverter_unavailable']`
- `brain4_reason = SAFE_HOLD stale_count=1 stale=sensor.fox_battery_soc~inverter_unavailable`
  — the behaviour that was missing on the day
- `likely_cause = "gateway reachable but modbus silent — RS485 wiring or inverter"`
  — correctly identifies the real fault type
- **Ledger survived**, recording `last_skip_reason: invalid_soc_kwh=0.000`;
  pre-fix this same event destroyed it. Real-world proof, not just a unit test.
Recovery: SoC 53, data_fresh True, SAFE_HOLD cleared, decision normal, watchdog
off, no errors. (Restoring required a foxess_modbus config-entry reload — the
states-API override I used for the test only clears when the integration next
publishes a CHANGED value.)

## Outcome
PASS — all three gaps closed and each proven by reproducing the real fault.
