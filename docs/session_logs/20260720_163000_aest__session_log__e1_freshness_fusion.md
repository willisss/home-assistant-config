# Session Log — E1: Freshness-Aware EV Sensor Fusion (deployed)

**Timestamp:** 2026-07-20 16:30:00 AEST
**Run type:** interactive (Rich present).
**Scope:** phase E1 of the EV modulation plan — make `ev_plugged_fused` and
`ev_soc_fused` survive a *stale* source, not merely an unavailable one.
**E2 not started.** Brain4 decision logic untouched.

## The defect

Observed 15:45 the same day: the car auto-started charging on plug-in. TeslaMate
published `plugged_in: on` immediately; tesla_fleet still read `off` from its
previous poll until ~15:58. `binary_sensor.ev_plugged_fused` therefore read `off`
and the guard was blind for ~13 min while the car pulled 3 kW from the home
battery.

Root cause: the fusion fell back to TeslaMate only when fleet was
`unknown`/`unavailable`. **A stale-but-VALID `off` is neither**, so the fallback
never engaged.

## Why the fix is asymmetric (the load-bearing detail)

Verified live before writing any code:

```
fleet cable:  last_changed 1146 s ago,  last_reported  544 s ago
teslamate:    last_changed 1456 s ago,  last_reported 1456 s ago   <- identical
```

- **tesla_fleet POLLS** — it re-writes state each poll, so `last_reported`
  genuinely tracks freshness and can be age-tested.
- **TeslaMate is MQTT** — it publishes **only on change**, so `last_reported ==
  last_changed` and a live-but-unchanged feed is indistinguishable from a dead
  one. Its liveness gate must stay `binary_sensor.teslamate_running` (proven by
  addon-stop fault injection, 17 Jul).

So freshness cannot be compared symmetrically. `last_changed` is useless for both
(it moves only on value change — the documented retained-MQTT trap).

## What shipped

**`binary_sensor.ev_plugged_fused`** — on **disagreement** between two otherwise
usable sources, believe **TeslaMate**: it knows within a second of the event,
while fleet lags up to a poll interval (~10 min observed when idle). Plus a
`FLEET_MAX_AGE` of 1800 s as a fail-closed backstop for a fleet feed that has
stopped polling entirely. New attributes `fleet_age_s` and `disagreement`; `source`
now also reports `teslamate_disagreement`.

**`sensor.ev_soc_fused`** — freshness backstop only, **deliberately no
disagreement rule**. SoC is continuous and the two sources routinely differ by a
percent or two from rounding and poll lag, so "they disagree" would fire
constantly. Plug state is boolean and a disagreement is unambiguous. A ~10 min SoC
lag is worth well under 1 kWh of EV-demand sizing.

## Verification — fault injection, not inspection

| injected | `ev_plugged_fused` | `source` |
|---|---|---|
| baseline (agree) | `on` | `fleet` |
| **fleet `off`, TeslaMate `on`** (the 15:45 bug) | **`on`** | **`teslamate_disagreement`** |
| fleet `unavailable` | `on` | `teslamate` |
| restored | `on` | `fleet` |

`check_config` → `[]`; YAML parsed in-container before deploy; backup at
`ev_charge_guard.yaml.bak_pre_e1_freshness_20260720_1620`.

## ⚠️ The injection also proved E1 IS NOT SUFFICIENT

During the injected disagreement the fused sensor was correct — **and the guard
still reported "Plug in when convenient"**.

`sensor.ev_charge_recommendation` reads `binary_sensor.eva_charge_cable`,
`device_tracker.eva_location` and `sensor.eva_battery_level` **raw**. It never
consumed the fused sensors at all. This was already flagged in memory as "the EV
recommendation chain reads RAW tesla_fleet — a real gap", and E1 does not close it.

**E1 makes the fused signals trustworthy; E2 is what makes anything consume them.**
Without the fault injection this would have shipped as "plug-in gap closed" and
been wrong. Design doc updated to make the coupling explicit.

## Next — E2

Re-home `sensor.ev_charge_recommendation`, `sensor.ev_charge_reason` and
`sensor.ev_recommended_charge_current` out of `.storage` into a package **and**
repoint them at `ev_plugged_fused` / `ev_soc_fused`.

Follow the v2-retirement pattern that worked: **deploy side-by-side with new
unique_ids reading the SAME raw inputs, verify byte-identical output, then repoint
inputs, then repoint consumers, then delete the originals and clean registry
ghosts.** `.storage` is not in git — back it up before touching.
