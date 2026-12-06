# Session Log — Restore Min SoC to 7% below the integration's UI clamp

**AI-WRITE-SYNC:** `wattle-pelican-forge-3308`

**Timestamp (AEST):** 2026-08-03 19:25:28
**Host/context:** HA box `ha` (192.168.1.9); FoxESS KH9.9 via Vircom RS485→TCP gateway
192.168.1.200:502, slave 247, `foxess_modbus` v1.15.0, adapter `direct`, prefix `fox`
**Previous marker observed:** `banksia-quokka-tender-4417`
(`20260803_175017_aest__session_log__hot_water_shelly_poweron_default.md`)

## Scope

Rich raised `number.fox_min_soc` from 7 → 10 by mis-clicking the stepper in the UI at
19:17:12 AEST, then could not put it back: the HA number entity carries
`native_min_value=10`, so the UI refuses any value below 10 and the previous setting
became unreachable through normal means.

Restore the register to 7. `min_soc_on_grid` deliberately untouched.

## Key finding — the clamp is UI-only

In `custom_components/foxess_modbus/entities/entity_descriptions.py`:

- `ModbusNumberDescription(key="min_soc", ...)` — `native_min_value=10`,
  `native_max_value=100`, but `validate=[Range(0, 100)]`
- `min_soc` → `ModbusAddressSpec(holding=41009, models=… | Inv.KH_PRE133 | Inv.KH_133)`
- `min_soc_on_grid` → holding `41011` for the same models

So 10 is a **presentation constraint on the number entity**, not a device or protocol
limit — the integration's own validator accepts 0–100, and the inverter had been
running at 7 until this evening. Writing 7 back is a restoration, not an override of a
safety limit.

## Actions performed

1. Identified the change: `number.fox_min_soc` `last_changed`
   2026-08-03T09:17:12Z with `user_id 83eaff044aa3459bbb3c8f300add7353` =
   **Rich** (owner, `is_owner: True`) — a human UI action, not an automation.
2. Read the integration source to obtain register addresses from the model definition
   rather than guessing. Confirmed configured model `KH9.9` / `inverter_base: KH`.
3. **Register identity proven before writing** via the supported
   `foxess_modbus.read_registers` service (`return_response=true`):
   `holding 41009-41011 -> {41009: 10, 41010: 100, 41011: 10}` — 41009 and 41011 match
   the two entity states exactly. This is the verification step the 2026-07 export-guard
   attempt skipped when it wrote a guessed register (51803) and silently failed.
4. Wrote via the supported service, not a raw socket:
   `foxess_modbus.write_registers {inverter: "Fox", start_address: 41009, values: "7"}`
   (schema: `values` is a comma-separated **string**, `cv.string`, split on `,`).

## Validation evidence

Register readback after write:
`{41009: 7, 41010: 100, 41011: 10}` — target changed, neighbours untouched.

HA entities followed on the next poll (both `last_changed` 09:24:23Z = 19:24:23 AEST):

- `number.fox_min_soc = 7`, `sensor.fox_min_soc = 7` — the entity **displays** 7 even
  though its UI minimum is 10, confirming the clamp governs input only
- `number.fox_min_soc_on_grid = 10`, `sensor.fox_min_soc_on_grid = 10` — untouched
- `sensor.battery_min_soc_active = 10.0` — correct, the on-grid floor is the active one

Tonight's operation unaffected, as intended: SoC 20%, `usable_battery_kwh` 3.56,
`Self Use`, `BRIDGE_SHORT_BLOCKED_PRICE gap=4.94 buy=0.37`. Brain4 reads the on-grid
floor live (`brain4_shadow.yaml:566`, `brain4_economics.yaml:687`, both
`states('number.fox_min_soc_on_grid') | float(10)`), so no hardcoded-constant mismatch
exists and nothing needed recalculating.

## Files touched

**Remote (box):** none. Single write to inverter holding register 41009 (7).
No YAML, helper, automation, dashboard or `.storage` change.
**Local (repo):** none.
**This log:** `/config/docs/session_logs/20260803_192528_aest__session_log__min_soc_restore_below_ui_clamp.md`

## Outcome

**PASS** — register restored to 7, verified by readback and by both HA entities
following, with `min_soc_on_grid` and tonight's decision path provably unchanged.

## Next actions

- No commit; no repository files changed and the working tree carries unrelated
  pre-existing modifications (see the 17:50 log for the list). Path-scoping rule applies.
- **Operational trap worth remembering:** any `number.*` entity whose
  `native_min_value` exceeds its current device value becomes a one-way ratchet through
  the UI. Same shape applies to `fox_min_soc_on_grid` (also clamped at 10) and to any
  other FoxESS number. Recovery is `foxess_modbus.write_registers` after proving the
  address with `read_registers`.
- Unchanged from the earlier log: battery still short for tonight, first slot at/below
  the 0.20 buy limit is 23:00.
