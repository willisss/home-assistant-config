# Session Log — Re-home EV solar-surplus sensor out of v2

1. **Timestamp (AEST):** see filename
2. **Host/context:** MacBook -> ssh `ha` (sudo tee) + HA REST API over https:8123
3. **Scope:** Sever the load-bearing Brain4 -> v2 dependency. Step 1 of v2 retirement.

---

## Why

The 17 Jul audit found `ev_charge_guard.yaml` reading
`sensor.solar_brain_solar_surplus_power_kw` — a RETIRED v2 template. That made the v2
fossil load-bearing for EV solar-follow charging and was the blocker to retiring v2: a
bulk delete would have silently broken EV charging.

## What

New `sensor.brain4_solar_surplus_power_kw` in `brain4_shadow.yaml`. Formula is a
**byte-for-byte copy** of the v2 original (templates.yaml:589):

```jinja
{% set pv = states('sensor.pv_power_fox') | float(0) %}
{% set load = states('sensor.fox_home_load_power') | float(0) %}
{% set charge = states('sensor.fox_battery_charge') | float(0) %}
{% set export = states('sensor.grid_export_power_kw') | float(0) %}
{{ [0, [export, pv - load - charge] | max] | max | round(3) }}
```

Deployed side-by-side FIRST, verified, then repointed the consumer — not both at once.

Depends only on FoxESS/grid sensors; no v2 inputs, so it is cleanly re-homeable.
Carries diagnostic attributes (pv/load/charge/export) plus `v2_parity`, which compares
against the v2 sensor and degrades to `v2 retired/absent` once v2 is deleted.

## Validation evidence

```
check_config -> valid ; template.reload 200

side-by-side parity (both live):
  sensor.brain4_solar_surplus_power_kw      = 0.002   v2_parity: match
  sensor.solar_brain_solar_surplus_power_kw = 0.002

formula diff (v2 vs brain4): IDENTICAL (empty diff)
  -> equivalent for EVERY input, not just tonight's zero-PV case. Parity at
     runtime only exercised the `export` branch (pv=0 at night), so structural
     proof was required rather than a single sample.

ev_charge_guard repoint — 3 refs moved, 0 v2 refs remain:
  BEFORE: state=0A reason="BLOCK not-charge-rec (Hold - enough charge)" surplus=0.0
  AFTER : state=0A reason="BLOCK not-charge-rec (Hold - enough charge)" surplus=0.0
  -> transparent
```

## Remaining Brain4 -> v2 references (all safe to delete through)

| v2 entity | Read by | On deletion |
|---|---|---|
| `sensor.solar_brain_solar_surplus_power_kw` | control refs: **none**; only the `v2_parity` diagnostic attribute | reads `v2 retired/absent` |
| `sensor.arbitrage_brain_v2_decision` | agreement tracker | goes stale; diagnostic only |
| `automation.arbitrage_brain_v2_apply_foxess_mode` | write gate (~20 sites) | `not is_state(...,'on')` renders TRUE when absent -> gate stays OPEN (deliberate) |

NOTE: an intermediate claim of "ZERO refs" to the v2 surplus sensor was WRONG — the
`v2_parity` attribute I had just added still referenced it. Corrected before commit.
No remaining reference can affect battery or EV control.

## Files touched

- Remote: `/homeassistant/packages/brain4_shadow.yaml`, `ev_charge_guard.yaml`
  (backups `*.bak_pre_rehome_20260717_1945`)
- Local: same + `docs/brain_v4/CURRENT_STATE.md` §3.1 rewritten
- md5 parity confirmed both packages.

## Outcome

**PASS** — load-bearing dependency severed, proven by structural diff plus unchanged
consumer output. v2 retirement is now unblocked.

## Next actions

- Remaining retirement: drop agreement tracker -> delete v2 blocks from
  `templates.yaml`/`automations.yaml`/`configuration.yaml` (all OUTSIDE `packages/` —
  confirm `sync-ha-down.sh` tracks them) -> remove `v2_parity`.
- **Confirm `v2_parity` reads `match` in daylight** — that is when the
  `pv - load - charge` branch is actually exercised.
- Sell side still never executed.
