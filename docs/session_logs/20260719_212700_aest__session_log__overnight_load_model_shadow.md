# Session Log — Overnight Load Model: Two Defects Found, Shadow Deployed

**Timestamp:** 2026-07-19 21:27:00 AEST
**Run type:** interactive (Rich present).
**Scope:** diagnosis of `sensor.brain4_overnight_required_kwh`'s load term; shadow
deployment of a corrected hour-of-day load projection. **No decision path changed.**

## Purpose

Started as a routine "how did the brain do today / are we OK overnight" check. The
health check passed cleanly, but validating the brain's own overnight projection
against measured load exposed two real defects in the overnight LOAD model, plus a
masking interaction that makes the obvious fix order dangerous.

## Health check (all green)

- Work-mode changes today: **2** (11:01→11:05 Force Charge @ 3c, then 21:00 Force
  Charge @ 18c). Trend 34/42/30/26/2/2 — the flapping fixes continue to hold.
- Zero Force Charge above `buy_limit`. The 11:01 charge was at **$0.03**, i.e. the
  `aggressive_buy_ok` branch (≤6c), correct.
- No brain/fox/ev/amber/teslamate ERROR or WARNING in the log.
- Watchdogs armed, last action 2026-07-17, none since.
- Gates: `write_gate_open` True, `data_fresh` True, armed on, override Auto,
  shadow_mode off.

**Unscheduled HA restart 18:52:56 → 18:57:02 AEST.** Cause not established (this is
the second unexplained restart — 15 Jul 21:45 was the first; still worth watching for
OOM). Post-restart audit of the `initial:` trap: **all 8 checked tuning knobs correct**
(friction 0.03, haircut 25.0, buy_limit 0.2, aggressive 0.06, anchor_basis_cap 0.08,
precharge 0.1, replacement horizon 24.0/window 3.0) and **accumulators not zeroed**
(`fox_corrected_charge_total_kwh` 3060.97, discharge 3799.05). The 17 Jul fixes held
across a real restart a second time.

## Defect 1 — the load term is the mean of a sawtooth

`sensor.brain4_overnight_required_kwh` anchors its load term to
`sensor.house_overnight_energy_avg_7d_clamped` → `sensor.house_overnight_energy_avg_7d`,
which is a `statistics` sensor with `state_characteristic: mean`
(`configuration.yaml:457`) over `sensor.house_energy_night`.

`sensor.house_energy_night` is a **utility_meter (tariff `night`) that resets daily**
(`last_reset` 2026-07-19T00:00 AEST, `next_reset` 2026-07-20T00:00, registry platform
`utility_meter`, unique_id `01KGH3707J7V2PKZYMJFKX3ADS_night`).

Time-averaging a resetting counter yields roughly **half** the true nightly total. The
meter's own `last_period` is **8.0 kWh** while the "7d average" derived from it reads
**5.5 kWh**. It is not an average of nightly energy — it is the mean height of a
sawtooth, a quantity with no physical meaning that happens to land in a plausible range.

## Defect 2 — window mismatch, and the scaling term is capped the wrong way

The live formula (`brain4_shadow.yaml`, "Brain4 Overnight Required kWh"):

```jinja
{% set overnight_energy = states('sensor.house_overnight_energy_avg_7d_clamped') | float(6) %}
{% set hrs = states('sensor.brain4_hours_until_dawn') | float(12) %}
{% set night_frac = [[hrs / 10, 0] | max, 1] | min %}
```

Two problems compound:

1. The source figure covers only the **`night` TARIFF window**, which excludes the
   evening peak — yet it is applied to `hours_until_dawn`, which at 17:45 spans the
   entire evening peak.
2. `night_frac` is **capped at 1**, so the model never scales UP for a horizon longer
   than 10 h. At 17:45 the horizon was 13.76 h and the model still charged for 10 h.

Measured hour-of-day load (recorder long-term statistics, 7 d, `sensor.fox_home_load_power`)
shows why no single scalar can work: **~0.56 kW at 03:00 vs ~1.5 kW (median) / 2.1 kW
(mean) at 18:00**.

## Measured evidence

Actual overnight house energy, 18:00→06:00, from hourly statistics means:

| Night | avg kW | kWh |
|---|---|---|
| 16 Jul | 0.778 | 9.33 |
| 17 Jul | 0.825 | 9.90 |
| 18 Jul | 0.895 | 10.74 |

The brain projected 5.5 kWh over 13.8 h at 17:45 — an implied **0.40 kW** against a
measured 0.83–0.90 kW.

Confirmed independently in real time: SoC fell **32% → 25% between 17:40 and 21:14**
(2.8 kWh over 3.5 h ≈ 0.8 kW), matching the measured profile, not the model.

## The masking interaction — this dictates fix order

`overnight_required` also reserves for an EV charge the EV guard will not deliver
overnight (`ev_charge_recommendation` = "Wait for solar or cheap price", 0 A; the
cheap-grid line is 6c and overnight bottomed at 14c). At 17:45 that phantom term was
**~5.7 kWh** and the load understatement was **~6 kWh**.

**The two errors are near-identical in size and cancel.** That is why the system has
been behaving acceptably despite both.

Removing the phantom EV reserve FIRST — which was the obvious-looking fix, and was
initially recommended to Rich earlier in this session before the load model was
validated — would have unmasked the understatement, flipped the bridge to SURPLUS,
skipped tonight's 21:00 charge, and run the battery to the inverter floor before dawn.
**Fix the load model before the EV term.**

This also corrects an earlier assessment in this same session that the house was
"covered on battery alone with ~1.5 kWh spare". It was not. House-only figures at
21:23 show a **1.61 kWh shortfall** to dawn, EV entirely excluded.

## Deployed (shadow only, feeds no decision)

**`/config/scripts/brain4_load_profile.py`** (new) — builds a median hour-of-day load
profile from recorder long-term `statistics` for `sensor.fox_home_load_power` (7 d) and
integrates it across the real horizon to dawn. Emits JSON.

- **Median, not mean**, across days: the Tesla is house load, so nights the car charged
  sit in this data (hour 18 spans 0.91–4.18 kW). The median is robust to those; the mean
  is not. Both are emitted (`projected_kwh` vs `projected_kwh_mean`).
- All hour-of-day arithmetic is done **in SQL in the DB's own frame** (recorder server TZ
  is AEST/SYSTEM), and `now` is read from the DB too, so the profile and the cursor can
  never drift into different frames. No `CONVERT_TZ`.
- Fails **loud** (`projected_kwh: null` → sensor `unknown`), never substitutes a
  plausible number. Correct for shadow; must be revisited before any live cutover, where
  it would need to fail toward "need more".

**`/config/packages/brain4_load_shadow.yaml`** (new) — one `command_line` sensor
(`scan_interval` 900, `command_timeout` 60) plus three template sensors:

| entity | meaning |
|---|---|
| `sensor.brain4_shadow_overnight_load` | corrected load projection to dawn |
| `sensor.brain4_shadow_overnight_required_kwh` | corrected load + safety + live EV term |
| `sensor.brain4_shadow_overnight_house_only_kwh` | corrected load + safety, EV excluded |
| `sensor.brain4_shadow_overnight_gap_kwh` | shadow gap vs `overnight_available` |

`--hours` is passed from the brain's **own** `sensor.brain4_hours_until_dawn`, so shadow
and live are always measured over an identical horizon.

**The EV term is DERIVED from the live sensor's attributes**
(`live − overnight_energy_kwh − safety_buffer_kwh`), not reimplemented.
`brain4_shadow.yaml` already carries twin decision/reason templates that must be
hand-synced; duplicating EV sizing a third time would add another drift surface.
Deriving it means the shadow differs from live in **exactly one term — the load**.

## Verification

- YAML parses; 4 unique_ids, no duplicates in-file, **0 collisions** across
  `packages/`, `templates.yaml`, `configuration.yaml`, and `core.entity_registry`.
- `homeassistant/check_config` → `[]` (valid).
- `homeassistant.reload_all`; all **4/4** entities came up computing.
- **Decision coupling: 0.** `grep -rn 'brain4_shadow_overnight'` across all live
  decision files, excluding the shadow package itself, returns **0 matches**. The live
  decision still reads `house_overnight_energy_avg_7d_clamped` (3 refs in
  `brain4_shadow.yaml`, unchanged).
- Reload done during an active Force Charge deliberately: if templates blink, the write
  gate requires `fresh` and so fails **closed** — it stops writing rather than writing a
  wrong mode. Work mode held `Force Charge` throughout.

## First reading (21:23 AEST, 10.3 h to dawn)

```
shadow_overnight_load            6.948 kWh   (mean-based variant 7.618)
live load term                   5.54  kWh
load_understated_by              1.41  kWh
ev_term_derived                  4.21  kWh
shadow gap                       5.82  kWh   (live gap 4.41)
house_only gap                   1.61  kWh   <- battery alone cannot reach dawn
```

Note the understatement is only 1.41 kWh at this hour because the remaining horizon is
almost all deep-night, where the flat model is roughly right. **The gap is largest in
the early evening** (~6 kWh at 17:45). Tomorrow ~17:00–18:00 is the observation that
matters.

## Tonight

Left running as-is. Force Charge fired 21:00:14 at 18c exactly as predicted; SoC
25% → 27% and climbing. The brain buys against its own 4.41 kWh gap while the true
house-only shortfall is 1.61 kWh, so it over-buys modestly — the safe direction, ~75c.

## Next

1. Watch `load_understated_by_kwh` across 2–3 evenings, especially 17:00–19:00.
2. **Unresolved before any live cutover:** on nights the car DID charge, its draw is
   inside the profile, while Brain4 adds EV demand separately via `ev_counted_kwh` —
   consuming both would double-count. The median suppresses but does not eliminate
   this. Needs resolving as part of the EV-term fix, not before it.
3. Only after 1–2 land: the phantom EV reserve.
4. Repo sync (`scripts/sync-ha-down.sh`) + commit — not done this session.
