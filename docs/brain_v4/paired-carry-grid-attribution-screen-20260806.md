# Supply-side grid-attributed charge screen — CORRECTED

**AI-WRITE-SYNC:** `cedar-kestrel-sextant-6042`
**Supersedes:** the first version of this file, published under
`jarrah-osprey-plumbline-3517` (`dc509ff`). **That version was wrong.** See §0.
**Relationship to the canonical screen:** the §13.3 pre-build gate is published at
`paired-carry-grid-attributed-volume-screen-20260806.md`
(`saffron-otter-compass-5821`, `dff9638`). This file is an **independent
supply-side measurement** answering a different question, plus the correction
record for the superseded version.
**Run date:** 2026-08-06

---

## 0. Correction record

The first version of this document reported that **0.0 kWh of grid-attributed
battery charging occurred below $0.10/kWh**, that all qualifying charge events
happened at $0.17–0.19, and that there were **zero end-to-end confirmable
campaigns** because of a structural anticorrelation between cheap import and grid
charging.

**Every one of those conclusions was an artifact of a 10-hour join
misalignment.** The corrected figure is the near-inverse: **86.8 kWh, or 64.6% of
all grid-attributed charging, occurred at or below $0.10/kWh**, and 8 of the 10
qualifying single-interval events occurred at a **$0.03/kWh** import price.

**Root cause.** The two permanent archive tables store **UTC-naive** datetimes,
while Recorder-derived timestamps extracted with `FROM_UNIXTIME()` are **AEST**
(the MariaDB server runs `SYSTEM` = AEST). The superseded screen joined the two
directly, shifting every price and solar lookup by 10 hours.

Verified rather than assumed, by comparing `amber_forecast_archive.actual_now`
against the Recorder's own `sensor.amber_general_price` under both readings:

| Archive `snapshot_ts` | Archive price | Price if AEST | Price if UTC |
|---|---:|---:|---:|
| 2026-08-06 08:26:58 | 0.39 | 0.20 | **0.39** |
| 2026-08-06 07:56:56 | 0.39 | 0.28 | **0.39** |
| 2026-08-06 07:26:56 | 0.42 | 0.41 | **0.42** |
| 2026-08-06 05:56:50 | 0.12 | 0.29 | **0.12** |
| 2026-08-06 05:26:48 | 0.12 | 0.25 | **0.12** |

Exact match on the UTC reading, no match on AEST. `brain4_solar_forecast_archive`
is the same: its p50 peak for 2026-08-05 sits at `slot_ts 01:30`, i.e. 11:30 AEST.

**Why it was invisible.** Under the wrong reading the first archived snapshot was
"03:00 at 3 c" — a pre-dawn trough, entirely plausible. Under the correct reading
it is "13:00 at 3 c" — a midday solar trough, which is what it actually is. The
defect produced a *plausible* series, not a broken one, and the resulting story
(cheap slots are solar slots, so the battery never grid-charges cheaply) was
coherent enough to survive scrutiny. This is the failure mode this project has
recorded repeatedly: a reading that looks right is not a reading that is right.
The standing note that the server TZ is AEST covers `FROM_UNIXTIME()` on Recorder
data; it does not cover the permanent archive tables, whose writer stores naive
UTC. **Any query joining `amber_forecast_archive` or
`brain4_solar_forecast_archive` to Recorder data must add 10 hours to the archive
side.**

Downstream impact of the same defect in earlier work:

- The **100-qualifying-price-pairs** figure is **unaffected** — it compares
  archive rows against other archive rows, so a uniform 10-hour shift changes
  nothing.
- The **49-of-100 solar-survivor** figure in the v4 review **was affected**; it
  joined archive solar and prices to Recorder SoC. The canonical corrected figure
  is **46**, per `dff9638`.
- No review verdict changes. The v4 solar-gate validation was directional
  (the gate admits roughly half of qualifying pairs across two clusters) and that
  conclusion survives at 46.

---

## 1. Question answered here

> How often do qualifying cheap windows naturally deliver at least 3.950 kWh of
> **genuinely grid-attributed** battery charging — not total charging?

This is the **supply-side** question: raw availability across all cheap windows,
irrespective of whether that window was also a viable campaign candidate. The
canonical §13.3 screen (`dff9638`) answers the stricter **candidate-side**
question — how many windows that already passed the price-pair and solar gates
also cleared 3.950 kWh — and reports 2 windows on 1 date, implying about 5.5
weeks to two distinct-date confirmations. The two results are compatible and
measure different stages of the same funnel; the canonical screen governs the
build decision.

## 2. Method and evidence integrity

Attribution is exactly design §3.2's incumbent `grid_share`, applied over a
merged step-function timeline of both power series:

```text
grid_share_t = clamp(fox_grid_consumption_kw / fox_battery_charge_kw, 0, 1)   when charge_kw > 0
grid_attributed_kwh += grid_share_t * fox_battery_charge_kw * dt_hours
total_charge_kwh    += fox_battery_charge_kw * dt_hours       # proxy only, never confirmable
```

| Series | Raw | Parsed | Discarded | Non-empty |
|---|---:|---:|---:|---|
| `sensor.fox_battery_charge` | 13,170 | 13,135 | 35 | ✔ |
| `sensor.fox_grid_consumption` | 57,005 | 56,970 | 35 | ✔ |
| Amber buy price (AEST-corrected) | 944 | 932 | 12 | ✔ |

All 82 discards characterised as legitimate states — 18 `unavailable` + 17
`unknown` per power series, 12 `NULL` prices. No silent zero coercion.

- **Window:** 2026-07-18 13:00 → 2026-08-06 16:14 AEST (19 days).
- **Gaps skipped** (> 300 s sample spacing): 2.7 h. **Active charging
  integrated:** 101.0 h.
- Per design §3.2, `fox_grid_consumption` includes whole-site load, so
  `grid_share` **over**-attributes; these figures are an upper bound.

## 3. Results

### A) Per single price interval — 319 intervals

| Threshold | Grid-attributed | Total-charge proxy |
|---|---:|---:|
| ≥ 1.000 kWh | 40 | 82 |
| ≥ 2.000 kWh | 22 | 25 |
| ≥ 3.000 kWh | 12 | 13 |
| **≥ 3.950 kWh** | **10** | 10 |

Median 0.006, p90 1.406, max 5.623 kWh. The ten qualifying intervals fall on
**3 dates** (23, 24, 29 Jul):

| Interval start | Grid kWh | Total kWh | Share | Buy price |
|---|---:|---:|---:|---:|
| 2026-07-29 11:57 | 4.315 | 4.315 | 100% | **$0.03** |
| 2026-07-23 10:26 | 4.443 | 4.443 | 100% | $0.14 |
| 2026-07-29 13:28 | 4.518 | 4.518 | 100% | **$0.03** |
| 2026-07-24 13:27 | 4.532 | 4.532 | 100% | **$0.03** |
| 2026-07-24 11:26 | 4.855 | 4.855 | 100% | **$0.03** |
| 2026-07-24 11:56 | 5.240 | 5.289 | 99% | **$0.03** |
| 2026-07-24 12:57 | 5.364 | 5.444 | 99% | **$0.03** |
| 2026-07-24 12:26 | 5.410 | 5.621 | 96% | **$0.03** |
| 2026-07-29 12:26 | 5.437 | 5.437 | 100% | **$0.03** |
| 2026-07-29 12:56 | 5.623 | 5.623 | 100% | **$0.03** |

**Eight of ten occurred at $0.03/kWh**, with grid share 96–100% — i.e. genuine
grid charging, not solar. A 4 kWh lot acquired at $0.03 sets the profit bar at
`0.03/0.88 + 0.06 = $0.094/kWh`, which the evening peak (20–29 c in this window)
clears with wide margin.

### B) Per contiguous cheap run (≤ $0.20 throughout) — 21 runs

≥ 3.950 kWh grid-attributed: **9 runs across 8 distinct dates** (19, 21, 22, 23,
24, 28, 30 Jul, 4 Aug), grid share 32–96%, max 31.6 kWh. The total-charge proxy
would report **18** — **exactly 2× overstatement**, which is why §13.3 forbids
treating it as confirmable. Run-start prices are higher ($0.10–0.20) because a
contiguous run averages across a long window; the interval reading in §3A is the
one that matches design §4's `exact_interval_charge_cap_kwh`.

### C) Grid-attributed charging by import price band

| Import price | Grid-attributed | Total charge | Mean share | Share of all grid-attributed |
|---|---:|---:|---:|---:|
| $0.00–0.05 | **66.3 kWh** | 95.4 | 70% | **49%** |
| $0.05–0.10 | **20.5 kWh** | 42.6 | 48% | **15%** |
| $0.10–0.15 | 21.1 kWh | 82.0 | 26% | 16% |
| $0.15–0.20 | 12.6 kWh | 23.7 | 53% | 9% |
| $0.20–0.30 | 3.2 kWh | 3.6 | 91% | 2% |
| above $0.30 | 10.5 kWh | 10.5 | 100% | 8% |

**At or below $0.10/kWh: 86.8 kWh — 64.6% of all grid-attributed charging.**

## 4. What this supports

The design's canonical acquisition assumption — a lot bought at roughly 5 c — is
**consistent with observed behaviour**, not contradicted by it. Nearly two-thirds
of this site's grid-attributed charging happens at or under 10 c, and the battery
routinely takes 4.3–5.6 kWh of near-100%-grid charge inside single 30-minute
intervals priced at 3 c.

The binding constraint is therefore **not** the availability of cheap
grid-attributed volume. It is the narrower candidate-side intersection measured
by the canonical screen: windows that clear the price pair, the solar-adjusted
headroom gate and the 3.950 kWh floor together. That remains 2 windows on 1 date
over this window, and the ~5.5-week estimate to two distinct-date confirmations
stands.

Nothing here argues for changing the 4 kWh lot, the eight-quantum confirmation
requirement, or the anchor contract. Design v5 remains `PASS`; this screen does
not implicate its logic.

## 5. Reproduction

- Recorder `states` for `sensor.fox_battery_charge` and
  `sensor.fox_grid_consumption`, timestamps via `FROM_UNIXTIME(FLOOR(ts))` (AEST).
- `amber_forecast_archive.actual_now`, timestamps via
  **`DATE_ADD(snapshot_ts, INTERVAL 10 HOUR)`** to convert UTC-naive → AEST.
  Omitting this is the defect corrected in §0.
- Discarded rows counted and characterised; every series carries a non-empty
  assertion; sample spacing capped at 300 s so a stale reading cannot integrate
  across an outage.
- All access `SELECT`-only. No executable, package, helper, entity, automation,
  actuator or live controller change. No shadow implemented or deployed.
