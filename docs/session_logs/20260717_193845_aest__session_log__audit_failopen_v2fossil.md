# Session Log — Deep audit: fail-open fix, doc corrections, v2 fossil

1. **Timestamp (AEST):** see filename
2. **Host/context:** MacBook -> ssh `ha` (sudo tee) + HA REST API over https:8123
3. **Scope:** Full audit of brain packages + docs. Rich's question: "have I created a
   beast too complicated to be manageable — any more gremlins waiting to bite?"

---

## Audit method

Mechanical, not eyeball: extracted every `states()/state_attr()/is_state()` reference
from the brain packages and resolved each against the 2693 live entities; compared
every `initial:` against its live value; classified every fallback default by fail
direction; checked for duplicate unique_ids; diffed doc claims against live.

## Healthy (verified, not assumed)

- **153/156 entity references resolve.**
- **No duplicate unique_ids** — the mean_1h registry-ghost trap is not repeated.
- **Price defaults fail CLOSED** — decision reads buy `|float(999)`, sell `|float(-999)`.
- **Single active writer.** `Legacy Battery Arbitrage Controller` (v1) and
  `arbitrage_brain_v2_apply_foxess_mode` can both write `select.fox_work_mode`; both
  are OFF. Cutover automations only ever turn v2 **off** — no path re-enables it.
- **`initial:` on cost-basis helpers is genuinely benign** — re-verified, not trusted:
  `needs_anchor` includes `trigger.platform == 'homeassistant'`, re-anchoring within
  seconds of start.
- **"Dead" sensors were a false alarm** — all 6 are dashboard tiles.

## GREMLIN 1 (fixed) — correlated fail-open in the cost-basis gate

An unavailable SoC arrives as `0.0` via `|float(0)`, indistinguishable from a flat
battery. From that ONE root cause, two things failed open together:

1. `cost_basis_per_kwh` hit its `else 0` branch -> basis **0** = "energy was free";
2. `anchor_valid`'s `current_battery_kwh <= 0.5` branch was satisfied ->
   `cost_basis_valid` stayed **ON**.

Cost-basis sell bar collapsed **15.1c -> 6c**, with the validity flag green. It also
zeroed the ledger. Two of three economic guards down on one trigger — correlated
failure, not defence in depth. Only `data_fresh` (itself only fixed this morning) and
the replacement gate were left.

**Observed live 2026-07-17 12:56-15:43 (2h47m)** during the RS485 outage — from the
recorder, not theory.

**Fix (3 layers):**
- SoC validity guard, first action in `brain4_maintain_battery_cost_basis`: if SoC is
  unavailable, mark basis invalid and `stop:` — freeze, don't zero. Mirrors
  `MIN_VALID_SOC_KWH` in `brain4_ledger.py`.
- `cost_basis_per_kwh` no-data branch returns **999** sentinel, not 0 — ignorance now
  fails CLOSED. All three consumers checked; `brain4_ledger.yaml` seed clamped
  (`|float(0.08)` alone does not help — 999 is a valid float).
- `anchor_valid` now requires `soc_known`, so the invariant survives someone
  reordering the guard.

**Proven by simulation, not asserted:** overrode `sensor.fox_battery_soc` ->
`unavailable`.
```
BEFORE FIX (observed 12:56-15:43):  basis 0     valid ON   ledger zeroed
AFTER FIX  (simulated 17:10):       basis 0.0803 (frozen)  valid OFF
                                    costed_energy 15.725 UNCHANGED (not zeroed)
                                    data_fresh False -> decision Self Use
```
Restored via `homeassistant.reload_config_entry` (entry 01KD2PCATVJGY8AC1M5HPX7993).
**Full self-heal in 43s**: soc=39, work_mode=Self Use, cost_basis_valid=on. No
spurious watchdog alert (last_action still 15:59:42, predating the test).

## GREMLIN 2 (fixed) — the doc documented a knob that does nothing

`CURRENT_STATE.md` §4 listed `solar_brain_replacement_margin` as "often the binding
sell constraint". The live gate reads `brain4_replacement_margin`. **Both exist, both
0.05** — tuning the documented one is a silent no-op. Corrected, plus the two new
replacement knobs added.

## GREMLIN 3 (fixed) — stale sell-gate description

§5 described `export >= expected_replacement + 0.05 ≈ 15.7c`. Today's fixes made it
two independent tests (cost-basis 15.1c, replacement 28.3c, binding = higher).
Rewritten.

## GREMLIN 4 (fixed) — grid-health tile was partly blind

`binary_sensor.brain4_grid_health_problem` tested `counter.brain4_volt_minutes_above_253`
and `sensor.brain4_hours_over_253v_7d/_90d`. **None has ever existed** — confirmed
absent from `states_meta`. Specced, never built. `|int(0)` zeroed them, so the tile
showed green "OK" while 3 of 5 attributes read `unknown`.

Stripped to what it can see (live voltage + grid loss). Deliberately did NOT rebuild
a counter + 2 statistics sensors to feed one tile that feeds no decision — overvoltage
history is already in the recorder via `sensor.fox_rvolt`. Complexity was the
complaint; this reduces it.

## GREMLIN 5 (documented, NOT actioned) — the v2 fossil

**49 v2-era entities still live and computing** beside Brain4 with near-identical
names. This is the root of gremlin 2, and the source of the `initial:` fossils
(2.08/12.283 = **0.169** = v2's basis, copied at fork).

**I was asked to retire them and did not — the inventory contradicted the premise.**
They are NOT inert:

| v2 entity | Read by | Criticality |
|---|---|---|
| `sensor.solar_brain_solar_surplus_power_kw` | `ev_charge_guard.yaml:57` | **LOAD-BEARING** — deleting breaks EV solar-follow |
| `sensor.arbitrage_brain_v2_decision` | agreement tracker | diagnostic |
| `automation.arbitrage_brain_v2_apply_foxess_mode` | write gate (~20 sites) | tests `not is_state(...,'on')` -> renders TRUE if deleted, leaving gate open (deliberate) |

A blind bulk delete breaks EV charging. Correct order: re-home
`solar_brain_solar_surplus_power_kw` into a Brain4 package -> drop/accept staleness of
the agreement tracker -> then delete. v2 lives in `templates.yaml` (55 refs),
`automations.yaml` (29), `configuration.yaml` (7) — all OUTSIDE `packages/`, so
`sync-ha-down.sh` may not even be tracking them.

**An earlier draft of the new §3.1 claimed only one dependency. That was wrong and was
corrected before commit.**

## Files touched

- Remote: `/homeassistant/packages/brain4_{economics,shadow,ledger}.yaml`
  (backups `*.bak_pre_failopen_20260717_1710`)
- Local: same + `docs/brain_v4/CURRENT_STATE.md` (§3 note, new §3.1, §4 knobs, §5 rewrite)
- md5 parity confirmed on all three packages.

## Validation evidence

```
check_config -> valid ; template.reload 200 ; automation.reload 200

healthy path unchanged after deploy:
  cost_basis 0.0803 | valid on | break_even 0.1212 | required 0.1512
  replacement 0.18  | risk_acceptable False | decision Self Use | work_mode Self Use
grid tile: state=off reason=OK, phantom attributes gone
ledger seed clamp: normal -> 0.08 ; 999 sentinel -> 0.08
```

## Outcome

**PASS** — 4 gremlins fixed and one documented-not-actioned. Fail-open proven fixed by
live fault injection with clean 43s recovery and no unintended actuation.

## Next actions

- **v2 retirement is a staged project, not a delete.** Re-home the EV surplus sensor first.
- Sell side STILL never executed. Bar 28.3c vs tonight's ~16c peak: correctly no sell.
- Open: MQTT credential rotation (awaiting Rich's decision).
