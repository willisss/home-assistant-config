# Session Log — Staleness Guard on the Tranche Ledger Sensor

**Timestamp:** 2026-07-19 22:00:00 AEST
**Run type:** interactive (Rich present).
**Scope:** add a staleness guard to `sensor.brain4_ledger`, plus the fail-direction
fix its introduction requires. **Shadow only — no decision path touched.**

## Why

Earlier tonight the tranche ledger was found frozen for two days while presenting
as healthy (see `20260719_215000_aest__session_log__ledger_tick_silent_death.md`).
The sensor `cat`s a JSON file, so a dead producer is invisible: the last good
payload keeps parsing and the sensor keeps serving it. This closes that hole.

## What was added

**1. `availability` template on `sensor.brain4_ledger`**

```jinja
{% set lu = value_json.last_update | float(0) %}
{{ lu > 0 and (as_timestamp(now()) - lu) < 1200 }}
```

20 min = **4 missed ticks** (the tick automation runs `/5`): long enough not to
flap on one slow run, short enough to catch death within the hour. **Fails
closed** — a missing or unparseable file yields `lu = 0` → unavailable, rather
than serving stale numbers as current.

**2. New `sensor.brain4_ledger_age` (minutes)**

Deliberately a **separate** `command_line` sensor with **no** availability
template. An unavailable entity exposes no attributes, so without this you could
see *that* the ledger was stale but not *how* stale. This is the sensor that
distinguishes "dead 3 hours" from "dead 3 days".

**3. Fail-direction fix on the two dependents (required by the above)**

`brain4_shadow_cheapest_cost` and `brain4_shadow_required_sell_price` both read
`state_attr('sensor.brain4_ledger', 'cheapest_cost') | float(0)`. That was
harmless *only* because the ledger was always available. Once the guard can take
it unavailable, `state_attr` returns `None` and `| float(0)` would render:

- cheapest cost **0** → "energy was free"
- sell bar **0** → "sell at any price"

A textbook fail-OPEN, and the exact pattern already recorded in the runbook
("audit fallback defaults by FAIL DIRECTION, not presence"). **Adding the guard
without this fix would have made things worse than leaving it alone.** Both now
resolve to `unknown`.

## Verification — fault injection, not inspection

Rewrote `last_update` in the summary JSON to a timestamp ~5 days old and forced
`homeassistant.update_entity`:

| entity | under fault | after restore |
|---|---|---|
| `sensor.brain4_ledger` | **unavailable** | `4` |
| `sensor.brain4_ledger_age` | **7701.9** min | `0.5` min |
| `sensor.brain4_shadow_cheapest_cost` | **unknown** | `0.07` |
| `sensor.brain4_shadow_required_sell_price` | **unknown** | `0.1395` |

Guard fires, age remains readable while the main sensor is unavailable, both
dependents fail to `unknown` rather than `0`, and the whole chain recovers on
restore. Real file restored from `/tmp/ledger_real.json`, temp copy removed.

`homeassistant/check_config` → `[]` before reload. Backup:
`brain4_ledger.yaml.bak_pre_staleness_guard_20260719_2155`.

## Live state at close

Ledger healthy and accumulating: `tranche_count` **4**, cheapest **0.07**,
dearest **0.18** — cheap solar and tonight's 18c grid import tracked as distinct
parcels, which is the entire point of the model and something it has not done
since 17 Jul.

## Note

The runbook gains a seventh trap tonight: a `command_line` sensor reading a file
cannot tell you its producer died — guard on a timestamp inside the payload, and
keep the age in a separate always-available sensor.
