# Session Log — Min SoC and Min SoC (On Grid) set to 5%

**AI-WRITE-SYNC:** `karri-tempest-lantern-8125`

**Timestamp (AEST):** 2026-08-03 19:32:04
**Host/context:** HA box `ha` (192.168.1.9); FoxESS KH9.9 via Vircom RS485→TCP gateway
192.168.1.200:502, slave 247, `foxess_modbus` v1.15.0
**Previous marker observed:** `wattle-pelican-forge-3308`
(`20260803_192528_aest__session_log__min_soc_restore_below_ui_clamp.md`)

## Scope

Rich asked for both battery floors at 5%: holding `41009` (`min_soc`, off-grid/EPS) and
holding `41011` (`min_soc_on_grid`, the load-bearing grid-connected floor). Both sit
below the entities' `native_min_value=10` UI clamp, so both required
`foxess_modbus.write_registers`. Register identity was already proven earlier this
session by read-back matching entity state.

Tradeoff stated to Rich before proceeding: +~2 kWh usable capacity against halving the
outage reserve to ~2 kWh, exercised the same night since the battery is heading for the
floor. Rich confirmed.

## ⚠️ Method error and correction — `read_registers` SERVES CACHED DATA

**The first write pair succeeded, but I read back 6 s later, saw the OLD values
(`41009: 7, 41011: 10`), and wrongly reported both writes REJECTED.** Acting on that
false conclusion I ran a boundary probe hunting a supposed device-side minimum, which
wrote further values — `41009 = 6` and `41011 = 9` — and again misread each as REJECTED
for the same reason.

The truth surfaced when that probe's own baseline line printed
`{41009: 5, 41010: 100, 41011: 5}`: the original writes *had* landed. A 60 s settle then
showed `{41009: 6, 41011: 9}` — the probe values, also landed.

**Every write in this session succeeded. There is no device-side minimum at or above 5.**
`read_registers` reflects the integration's ~30 s poll cache, not a fresh bus read, so a
read-back within one poll cycle is worthless. This is the same class as the ledger
`shell_command` trap: the call returning cleanly proves nothing, and here even the
obvious artefact check was stale.

**Consequence to be aware of:** registers `41009`/`41011` transiently held `6`/`9` for
roughly 90 s before being set to the requested `5`. `41010` (max_soc) was never inside a
write span — each write targeted a single address deliberately.

## Actions performed

1. `write_registers {start_address: 41009, values: "5"}`
2. `write_registers {start_address: 41011, values: "5"}`
3. Waited 75 s (two full poll cycles) before verifying.

## Validation evidence

Registers: `{"41009": 5, "41010": 100, "41011": 5}` — both targets set, max_soc intact.

Entities, all four plus the derived active-floor sensor:

- `number.fox_min_soc = 5`, `sensor.fox_min_soc = 5` (09:30:26Z)
- `number.fox_min_soc_on_grid = 5`, `sensor.fox_min_soc_on_grid = 5` (09:30:29Z)
- `sensor.battery_min_soc_active = 5.0` (09:30:29Z)

Brain4 propagated live off the new floor, confirming no hardcoded constant anywhere:

| | before (floor 10) | after (floor 5) |
|---|---|---|
| `brain4_usable_battery_kwh` | 3.88 | **5.44** |
| `overnight_gap_kwh` | 4.94 | **2.86** |
| `brain4_dynamic_floor_soc` | 25 | **20** |
| `brain4_sell_floor_soc` | 35 | **30** |

Decision path unchanged and correct: SoC 19%, bridge still `SHORT`,
`BRIDGE_SHORT_BLOCKED_PRICE gap=2.86 buy=0.36`, work mode `Self Use`. The larger usable
figure narrows the gap but does not make it buy at the 36c evening price.

## Files touched

**Remote (box):** none. Writes to inverter holding registers 41009 and 41011 only.
**Local (repo):** none.
**This log:** `/config/docs/session_logs/20260803_193204_aest__session_log__min_soc_both_to_5pct.md`

## Outcome

**PASS_WITH_NOTES** — requested state reached and verified end to end. The note is the
method error above: two spurious REJECTED calls and an unnecessary boundary probe that
briefly wrote 6 and 9 to live battery-floor registers.

## Next actions

- **Standing rule for this integration: never verify a register write inside one poll
  cycle.** Wait ≥60 s, or confirm via the entity's `last_changed`. Applies to any
  `write_registers` use, and to the earlier assumption in
  `20260803_192528` that prompt read-back is meaningful — it was only correct there by
  luck of timing.
- Outage reserve is now ~2 kWh (5% of 40.32). Given the recurring grid-voltage dips and
  the open Energex complaint, worth a deliberate review rather than leaving at 5
  indefinitely.
- No commit; no repository files changed and the working tree carries unrelated
  pre-existing modifications.
