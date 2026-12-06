# Session Log — Step 4: ranked window engine, oracle tests, inert shadow, 31-day replay

1. **Timestamp (AEST):** see filename
2. **Host/context:** MacBook -> ssh `ha` (sudo) + supervisor-proxy REST + recorder DB + core-container python
3. **Scope:** NEW inert components only — no live package consumed them and no live decision changed. Step 4 of the reviewed plan (Steps 1+2 landed earlier today as 4ca269d / 276192f; Step 3 armed for tomorrow's dawn gate).

---

## Delivered

- **`config/scripts/brain4_ranked_engine.py`** — stateful ranked buy/sell engine:
  exact 5/30-min interval parsing (true `start_time`/`end_time`; `nem_date` only
  as an END fallback), current interval merged from the price sensor's own attrs
  (recon confirmed they carry exact boundaries; starts land at :00:01 and are
  normalised), Brisbane day-anchored minute budget B = rank_slots × 30 with
  persisted spent-minutes (downtime-with-latch counts as spent), tie rule
  (cheaper OR equal-and-earlier), enter/exit hysteresis, atomic locked state
  writes, bootstrap ≠ corrupt (corrupt set aside as `.corrupt-<ts>`), stale
  forecast and db errors fail closed, `generated_ts` for surface freshness.
- **`config/packages/brain4_ranked_shadow.yaml`** — 60 s command_line sensor +
  two freshness-enforcing surface binary_sensors (engine liveness ≤120 s AND
  now inside the evaluated interval; sell surface advisory-only). FEEDS NOTHING;
  isolation greps extended here and in START_HERE.
- **`docs/brain_v4/Ground-Up-Model/tests/test_brain4_ranked_engine.py`** —
  44 oracle checks: ties, 5-min rows, rollover, restart-mid-latch/downtime
  spend, corrupt, bootstrap, zero-eligible, hysteresis, hard bound, limit-hover
  margin, time hysteresis. ALL PASS.
- **`scripts/ranked_window_replay.py`** — 31-day raw-Recorder replay through the
  SAME engine code with counterfactual decision reconstruction (recorded
  `brain4_reason` branch position vs the four affected branches, recorded
  predicate inputs per tick).

## The replay earned its keep — two engine defects found and fixed

Iteration 1 (**FAIL**: 5 budget + 4 transition violations):
- Hard stop at B+30 let restart gaps while latched overshoot to 235 min.
  **Fix: stop at B** — the +30 is slop allowance, not an extra grant.
- Price hovering at the 0.20 limit flipped plain eligibility every 5-min
  repricing (24 transitions/day worst). **Fix: 2c exit-price margin.**

Iteration 2 (**FAIL**: 1 budget [restart-day gap, wall-clock only] + 4 transition):
- Remaining churn was forecast REPRICING swinging better_min across the exit
  threshold — a minutes-deadband cannot damp it. **Fix: time hysteresis**
  (min-hold + re-entry refractory; safety exits never delayed). Replay metric
  split into wall/controlled minutes: an engine cannot release a latch while
  nothing runs it; spent-accounting already charges the gap.
- Refractory stamping bug caught by the oracle: bootstrap suppression of a
  brand-new entry must NOT arm the refractory (only releasing an ESTABLISHED
  latch is churn).

Iteration 3 at 15-min constants: one day (30 Jun) at exactly 16 transitions.
**Constants widened to 20/20** (≥40-min cycle bound); oracle timings unaffected.

## Final acceptance (31 days, 2026-06-23 → 07-23)

```
budget_violations=0  zero_day_violations=0  transition_violations=0   PASS
buy asserted 176-188 min/day (B=180, bound B+30), wall == controlled everywhere
transitions median ~6-8/day, max 10
counterfactual: 536 buy minutes ≈ 47.4 kWh @5.3 kW est, median prices 3-10c
counterfactual SELL: 0 minutes — independent confirmation no profitable sell existed
```

## Live at close

`sensor.brain4_ranked_shadow` status=ok, fresh (≤60 s), correctly OFF at the
evening peak; state file valid; isolation greps empty; live decision untouched
(Self Use throughout). State was reset before the soak — the clock starts
2026-07-24 00:00.

## Gates now standing

- **Step 6b (ranked BUY activation):** soak ≥3 complete local days from 24 Jul
  incl. one eligible + one zero-eligible day, plus this replay evidence.
- **Step 6c (ranked SELL):** separate approval; surface is advisory-only.
- **Step 3 (Phase B):** unchanged — dawn scoring task fires 07:45 tomorrow.

## Outcome

**PASS** — Step 4 complete: engine oracle-proven, replay-accepted, soaking inert.
