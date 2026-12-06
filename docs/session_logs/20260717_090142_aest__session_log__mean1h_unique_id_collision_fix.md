# Session Log - brain4_house_load_mean_1h: unique_id collision (not a broken sensor)

- Host: SSH `ha`, HA REST + websocket API. Scope: properly fix
  sensor.brain4_house_load_mean_1h, unavailable since 15 Jul 21:46 (~35h) and
  not revived by homeassistant.reload_all.

## Diagnosis — the sensor was never broken
`sensor.brain4_house_load_mean_1h` showed `"restored": true` — a registry
GHOST replayed from the restore-state cache that no platform owned. The
entity registry held TWO entries:

  sensor.brain4_house_load_mean_1h    unique_id=brain4_house_load_mean_1h_w  <- orphan
  sensor.brain4_house_load_mean_1h_2  unique_id=brain4_house_load_mean_1h    <- the real one

The YAML declares `unique_id: brain4_house_load_mean_1h`. That unique_id was
already registered to `..._2`, so the statistics platform loaded its sensor
there — healthy all along (state 1.52 kW, age_coverage_ratio 0.99,
source_value_valid true). The orphan (unique_id suffix `_w`, likely left from
when the source sensor was in Watts) squatted on the canonical entity_id, and
every template referenced the orphan -> always unavailable -> fallback path.
reload_all could never fix this: the platform was fine; the entity_id was taken.

## Fix (supported websocket entity-registry API, not hand-editing .storage)
1. `config/entity_registry/remove` the orphan sensor.brain4_house_load_mean_1h
   (unique_id brain4_house_load_mean_1h_w).
2. `config/entity_registry/update` rename sensor.brain4_house_load_mean_1h_2
   -> sensor.brain4_house_load_mean_1h.
Now unique_id `brain4_house_load_mean_1h` maps to the canonical entity_id and
matches the YAML, so the platform will claim it correctly across restarts.
Backup: /config/.storage/core.entity_registry.bak_pre_mean1h_fix_20260717.
No YAML changed (registry-side fix only).

## Validation
- sensor.brain4_house_load_mean_1h = 1.52 kW, `restored` false,
  age_coverage_ratio 0.99, source_value_valid true. `..._2` now Entity not found.
- sensor.brain4_house_load_rolling_kw 0.545 -> 1.51 (now the real clamped 1h
  mean instead of the overnight-avg fallback).
- IMPORTANT: sensor.brain4_overnight_required_kwh stayed at 6.95 kWh
  (overnight_energy 5.45 + safety 1.5) despite rolling_load ~tripling — because
  the 2026-07-16 hardening anchors overnight load to
  house_overnight_energy_avg_7d_clamped, NOT rolling_load x hours. Pre-hardening
  this same change would have ballooned overnight_required to ~32+ kWh and
  restarted the Force Charge flapping. The two fixes are complementary and the
  hardening is what makes restoring the real mean safe.
- Day bridge_required 1.76 kWh (sane), bridge SURPLUS, decision Self Use,
  no errors in the container log.

## Outcome
PASS — root cause was a duplicate/orphaned registry entry, now removed; the
real statistics sensor holds the canonical entity_id and survives restarts.
