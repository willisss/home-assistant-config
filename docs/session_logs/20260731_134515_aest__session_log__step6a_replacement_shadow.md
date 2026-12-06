# Session log: Step 6a — minute-weighted replacement price (shadow deployed)

**When:** 2026-07-31 13:45 AEST
**Scope:** new inert shadow + engine. No live decision, actuator or consumer changed.

## Why this ran

Rich asked to proceed with **Step 6b (ranked BUY)**. Before touching it I checked
the six-step plan (`~/.claude/plans/logical-giggling-music.md`) and found **Step 6a
was never deployed** — grepping `brain4_economics.yaml` for every 6a marker
(`coverage_ok`, minute-weight, union, clipped) returned nothing.

6a is not a formality for 6b: it carries the per-consumer fail-safe
(*"on failure `coverage_ok: false` … `arb_buy_ok` → false; `ev_protect` → false"*).
`arb_buy_ok` is a live buy gate. Wiring ranked BUY first would activate a
grid-charging path whose economics inputs have no coverage fail-safe behind them,
on a system where bad buy logic previously cost real money (88 kWh of peak imports
on the June bill). Rich chose to do 6a first.

## Defects confirmed in the incumbent v3 template

All four verified against live data and 30 days of history, not theorised:

1. **Unweighted mean.** v3 averages `per_kwh` across slots regardless of duration.
   Amber mixes 5-min and 30-min slots. Live at 13:35 today: eleven cheap 5-min
   slots were **55 of 180 window minutes but 11 of 16 entries**, pulling the mean
   to 0.0964 against a minute-weighted 0.1259. The window's tail held the evening
   ramp (0.32, 0.35) which was correspondingly under-weighted.
   *Economic basis:* you refill over TIME. At ~9 kW a 5-min slot delivers ~0.75 kWh
   against a ~22 kWh refill. Minutes are the honest weight.
2. **No coverage gate** — a partially-covered window still produced a confident number.
3. **Double counting** — no overlap handling; duplicates could skew the mean and
   make a sparse window look covered.
4. **Interval-end as instant** — v3 tests `nem_date`, the interval END, as the slot's
   position, so a 30-min slot is treated as occurring wholly at its end.

Plus the refill point itself: **`hours_until_refill` cannot report 0.0 in v3**,
because Amber's forecasts array excludes the in-flight interval. Verified live:
buy **$0.09** against a **$0.20** limit reported **0.12 h**, not 0.0 — shifting the
entire 3 h pricing window ~8 min late.

## What was built

* `/config/scripts/brain4_replacement_engine.py` — pure, no IO, no HA imports.
  Minute-weighted mean over `[max(refill_start, now), refill_start + window]`,
  coverage from the **union of clipped intervals** (so duplicates/overlaps
  contribute no new covered minutes and cannot satisfy the gate), 5-min tolerance.
  Also `hours_until_refill()` returning **0.0** when the current interval qualifies.
* `/config/scripts/test_brain4_replacement_engine.py` — **71 oracle tests**, all passing.
  **Verified by mutation, not just by passing:** breaking the weighting (3 failures),
  the union (9), the current-interval fix (4), or the coverage gate (5) each fails
  the suite. Restored → 71/71. This was deliberate — a suite that passes first try
  is exactly where this project has been burned by circular validation before.
* `/config/scripts/brain4_replacement_shadow.py` — SELECT-only recorder reads, no HA
  API token, mirroring `brain4_ranked_engine.py`'s `recorder_db_url` pattern.
* `/config/packages/brain4_replacement_shadow.yaml` — `sensor.brain4_replacement_shadow`
  + a separate `..._age` sensor, both carrying the **ledger staleness-guard pattern**.

## 30-day replay evidence

1458 snapshots (30-min sampling), 1–31 Jul, from the recorder `states` table.
**`amber_forecast_archive` cannot support this replay** — it stores `slot_ts` with
no interval boundaries (the documented Step 7 gap), so it cannot express duration.

| Result | Value |
|---|---|
| `coverage_ok` TRUE | **1458/1458 (100%)** |
| price delta (6a − v3) | mean **+0.0033**, median **+0.0003** |
| direction split | 46.6% higher, 44.4% lower — balanced, not a systematic loosening |
| 30c sell decision flips | 114 snapshots (7.8%) |
| `hours_until_refill` corrected | **1048/1458 (71.9%)**, median shift 10.2 min, max 150 min |
| overlapping / invalid slots | 0 / 0 in 30 days |

**The 100% coverage result is the key safety finding** — the fail-safes would never
have fired spuriously, which is what makes wiring them safe at cutover. The union
and coverage logic is insurance against degraded forecast data, not a correction of
normal data.

**Largest downward corrections investigated** (to −0.4758): all are price **spikes**,
where Amber drops to 5-min resolution and v3's unweighted mean let brief spike slots
dominate — one produced a **$0.59** replacement price and a ~$0.74 sell bar that
would block all selling. Minute-weighting correctly dilutes a 5-min spike to 5/180
of the window. Only 4 snapshots (0.27%) move beyond −0.05. Confirmed these are *not*
the v3 no-slot fallback path (`v3_n` was 9, not 0).

## Verification

1. YAML validated with the `!include`-tolerant loader.
2. `homeassistant/check_config` — clean.
3. `command_line.reload` only (no core restart, so no `initial:` exposure).
4. **Isolation** — `brain4_replacement_shadow|brain4_replacement_engine` across all
   packages + `automations.yaml`: only the new file itself.
5. No duplicate `unique_id`s.
6. Single-writer invariant intact: `grep -c fox_work_mode /config/automations.yaml` = 0.
7. Zero errors/exceptions in docker logs post-reload.
8. **Staleness guard proven by fault injection:** available at 0/600/1199 s,
   **unavailable at 1201/5000 s**, and unavailable on an unparsable payload (lu=0) —
   fails CLOSED.

Live at deploy: shadow **0.1413** vs live v3 **0.1008** (delta +0.0405), coverage
100% (180/180 min), `hours_until_refill` **0.0** (`current_interval`) vs live v3 0.13.

## Status / next

Shadow only. `sensor.brain4_expected_replacement_price` (v3) still feeds every
consumer; nothing repointed. **Step 6b remains blocked** — and separately still has
its own unmet soak gate (`ranked_zero_eligible_days` 0, needs ≥1, across 8 days).

**Cutover (not done, needs approval) would require:**
* an architecture decision — the live sensor is a *template*; the shadow is
  `command_line`. Making a decision-critical sensor depend on a command_line
  producer adds the ledger's silent-death failure mode. Either port the algorithm
  to Jinja (verified against the Python engine) or keep command_line WITH the
  staleness guard and make consumers fail closed on unavailable. **Recommend
  deciding this explicitly rather than by default.**
* wiring `coverage_ok` fail-safes into **both** twin templates (decision ~1170,
  reason mirror ~1308) — `str.replace` will hit both; re-grep after.
* external review, as every comparable live-economics change has had.

**Note the direction of travel:** 6a makes the sell bar slightly *higher* on median
(+0.3c) and materially higher during spikes. That is the opposite direction from the
self-fund goal discussed 30 Jul — worth holding both in mind together.

Repo: engine, tests, shadow script and package are uncommitted, alongside the
pre-existing 5-day backlog. Replay script kept in the repo tree (per the
`scripts/ranked_window_replay.py` convention), not on the box; the two ad-hoc
replay files were removed from `/config/scripts/`.
