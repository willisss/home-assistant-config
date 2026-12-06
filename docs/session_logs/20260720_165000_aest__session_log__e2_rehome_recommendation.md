# Session Log — E2: Re-home `ev_charge_recommendation` and Repoint to Fused Sensors

**Timestamp:** 2026-07-20 16:50:00 AEST
**Run type:** interactive (Rich present).
**Scope:** phase E2 — move the EV control law out of `.storage` into a package,
repoint it at the fused sensors, and fix a fail-open found while doing it.
**Brain4 battery logic untouched.**

## Why E2 had to follow E1

E1 made `binary_sensor.ev_plugged_fused` handle a stale fleet source correctly —
but fault injection immediately afterwards showed the guard **still** reported
"Plug in when convenient", because `sensor.ev_charge_recommendation` read
`binary_sensor.eva_charge_cable`, `device_tracker.eva_location` and
`sensor.eva_battery_level` **raw** and never consumed the fused sensors at all.
E1 made the signals trustworthy; E2 is what made anything consume them.

## Inventory — five helpers, not three

Mapped via `core.entity_registry` → `config_entry_id` (slug-grep misses these
entirely — they exist in no YAML file):

| entity | status |
|---|---|
| `sensor.ev_charge_recommendation` | **re-homed in E2** |
| `sensor.ev_charge_reason` | still `.storage` (E2b) |
| `sensor.ev_recommended_charge_current` | still `.storage` (E2b) |
| `sensor.ev_smart_target_soc` | still `.storage` (E2b) |
| `sensor.ev_smart_expected_topup_kwh` | still `.storage` (E2b) |

Only the one whose **logic changed** needed moving now; the rest are referenced by
entity_id and can be re-homed for hygiene later without urgency. That scoping is
what kept this change small.

`.storage` backed up first (it is not in git):
`/config/backups_storage/storage_pre_e2_20260720_1635.tar.gz` (7.5 MB).

## Parity before swapping

Rendered the old (`.storage`, raw inputs) and new (fused inputs) templates side by
side through `/api/template` **before** touching anything:

| condition | OLD | NEW | |
|---|---|---|---|
| current conditions | Wait for solar or cheap price | Wait for solar or cheap price | **SAME** |
| fleet stale `off`, TeslaMate `on` | **Plug in when convenient** | Wait for solar or cheap price | DIFFER — the fix |
| restored | Wait for solar or cheap price | Wait for solar or cheap price | **SAME** |
| raw SoC `unknown` | **Charge - below reserve** | Wait for solar or cheap price | DIFFER — see below |

So the move is behaviour-preserving except in exactly the two cases intended.

## Second defect, found by the parity test — unknown SoC was a FAIL-OPEN

`soc = states('sensor.eva_battery_level')|float(0)` turned an unknown SoC into
**0**, which is `<= ev_minimum_reserve_soc` (55), which selects
**"Charge - below reserve" — charge at any price.**

All 12 `eva_*` entities go `unknown` whenever the car sleeps, so this was reachable
in normal operation, and it fires the one branch that ignores price. Now
`soc_known` is tested explicitly and fails closed to "Hold - SoC unknown".

## Migration mechanics (recipe worth reusing)

1. back up `.storage`
2. `DELETE /api/config/config_entries/entry/01KRA5EJ7NY7KJP0T51X55PM7B`
3. wait for `.storage` to flush, **confirm the registry row is gone** (it showed 1
   immediately after the delete and 0 after ~15 s — `.storage` writes lazily, so
   checking too early looks like a ghost)
4. deploy the package sensor with the canonical name
5. reload

Deleting the config entry removes its registry row automatically, so the package
version claims the canonical `entity_id` with **no `_2` suffix and no ghost to
clean**. During the gap the entity is absent and `ev_effective_charge_current`
falls to 0 — the safe direction.

Result: `sensor.ev_charge_recommendation`, `platform=template`,
`unique_id=ev_charge_recommendation_pkg`, `config_entry_id=None`.

## Verification — end-to-end injection

| injected | recommendation | plug source | amps |
|---|---|---|---|
| baseline | Wait for solar or cheap price | fleet | 0 |
| **fleet stale `off` + TeslaMate `on`** | **Wait for solar or cheap price** | **teslamate_disagreement** | 0 |
| fleet `unavailable` | Wait for solar or cheap price | teslamate | 0 |
| restored | Wait for solar or cheap price | fleet | 0 |
| **both SoC sources `unknown`** | **Hold - SoC unknown** | fleet | 0 |
| SoC restored | Wait for solar or cheap price | fleet | 0 |

**The blind window is closed.** Pre-E2 the first row would have read "Plug in when
convenient". The SoC test ran at a live price of **0.35** — precisely the condition
under which the old fail-open would have charged the car at peak.

`check_config` → `[]`; YAML parsed in-container before deploy; backup at
`ev_charge_guard.yaml.bak_pre_e1_freshness_20260720_1620`.

## Known wart left in place deliberately

The "Charge - absorb solar" branch still gates on `sensor.arb_solar_pressure_kwh`,
a 24 h **forecast** that reads high at night — the runbook warns against gating
live decisions on forecasts. It is backstopped downstream
(`ev_effective_charge_current` re-gates on the live
`brain4_solar_surplus_power_kw`), so it cannot actually deliver current on a
forecast alone. Folded into the E5 controller rather than patched here — one change
at a time.

## Next

- **E2b** — re-home the remaining four `.storage` helpers (hygiene, no urgency).
- **E3** — shadow the modulating control law; confirm 1–4 A holds under load using
  the measured-house-load method.
- **Phase C stays blocked until E5.**
