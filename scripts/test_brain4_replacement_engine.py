#!/usr/bin/env python3
"""Oracle tests for the Step 6a replacement engine.

Dependency-free (no pytest) so it runs anywhere, including on the HA box.
Every expected value below is computed by hand in the assertion message so a
failure says what the right answer was and why.
"""

import sys

from brain4_replacement_engine import (
    compute,
    hours_until_refill,
    normalise_slot,
    snap_minute,
    parse_ts,
)

T0 = 1785398400.0  # minute-aligned epoch
MIN = 60.0
HOUR = 3600.0

PASS = 0
FAIL = 0


def check(label, got, want, tol=1e-6):
    global PASS, FAIL
    if isinstance(want, float) and isinstance(got, (int, float)) and got is not None:
        ok = abs(got - want) <= tol
    else:
        ok = got == want
    if ok:
        PASS += 1
    else:
        FAIL += 1
        print(f"  FAIL {label}\n        got  {got!r}\n        want {want!r}")


def slot(start_min, end_min, price, **extra):
    """Build a forecast entry using Amber's real shape, including the :01
    start-second quirk."""
    entry = {
        "start_time": _iso(T0 + start_min * MIN + 1),
        "end_time": _iso(T0 + end_min * MIN),
        "per_kwh": price,
        "duration": int(end_min - start_min),
    }
    entry.update(extra)
    return entry


def _iso(ts):
    from datetime import datetime, timezone
    return datetime.fromtimestamp(ts, tz=timezone.utc).isoformat()


# ---------------------------------------------------------------- parsing --
print("parsing / normalisation")

check("snap :01 start down to boundary", snap_minute(T0 + 1), T0)
check("snap exact boundary unchanged", snap_minute(T0), T0)
check("parse Z suffix", parse_ts("1970-01-01T00:00:00Z"), 0.0)
check("parse epoch passthrough", parse_ts(1234.0), 1234.0)
check("parse junk -> None", parse_ts("not-a-time"), None)
check("parse None -> None", parse_ts(None), None)

s = normalise_slot(slot(0, 30, 0.10))
check("normalised start snapped", s["start"], T0)
check("normalised end", s["end"], T0 + 30 * MIN)
check("normalised price", s["price"], 0.10)

check("missing price -> None", normalise_slot({"start_time": _iso(T0), "end_time": _iso(T0 + 60)}), None)
check("zero-length -> None", normalise_slot(slot(10, 10, 0.1)), None)
check("reversed -> None", normalise_slot(slot(30, 10, 0.1)), None)
check("non-dict -> None", normalise_slot("nope"), None)

# derive start from end + duration
derived = normalise_slot({"end_time": _iso(T0 + 30 * MIN), "duration": 30, "per_kwh": 0.2})
check("start derived from duration", derived["start"], T0)


# ------------------------------------------------------- minute weighting --
print("minute weighting")

# 30 min @ 0.10 then 5 min @ 0.40 over a 35-min window.
# Unweighted mean would be 0.25 -- the v3 bug. Minute-weighted:
#   (30*0.10 + 5*0.40) / 35 = (3.0 + 2.0) / 35 = 0.142857
r = compute([slot(0, 30, 0.10), slot(30, 35, 0.40)],
            now_ts=T0, refill_start_ts=T0, window_hours=35 / 60.0)
check("weighted price != unweighted mean", r["price"], 0.1429, tol=5e-5)
check("weighted coverage full", r["coverage_ok"], True)
check("weighted covered minutes", r["covered_min"], 35.0)
check("weighted slots used", r["slots_used"], 2)

# equal durations must reduce to the plain mean
r = compute([slot(0, 30, 0.10), slot(30, 60, 0.20)],
            now_ts=T0, refill_start_ts=T0, window_hours=1.0)
check("equal durations == plain mean", r["price"], 0.15)


# -------------------------------------------------------- union / overlap --
print("union coverage")

# Exact duplicates must add NO coverage and must not skew the price.
dup = slot(0, 30, 0.10)
r = compute([dup, dict(dup), dict(dup)],
            now_ts=T0, refill_start_ts=T0, window_hours=0.5)
check("duplicates covered once", r["covered_min"], 30.0)
check("duplicates price unskewed", r["price"], 0.10)
check("duplicates counted as overlapping", r["slots_overlapping"], 2)
check("duplicates satisfy only their own minutes", r["coverage_ok"], True)

# Three duplicates of a 5-min slot cannot satisfy a 30-min window.
five = slot(0, 5, 0.10)
r = compute([five, dict(five), dict(five), dict(five), dict(five), dict(five)],
            now_ts=T0, refill_start_ts=T0, window_hours=0.5)
check("duplicates cannot fake coverage", r["coverage_ok"], False)
check("duplicate coverage stays 5 min", r["covered_min"], 5.0)
check("insufficient coverage reason", r["reason"], "insufficient_coverage")

# Partial overlap: second slot only contributes its new minutes.
# 0-30 @0.10, 20-50 @0.30 -> union 0-50; weighted = (30*0.10 + 30*0.30)/50
#   second contributes 30..50 = 20 min  => (3.0 + 6.0)/50 = 0.18
r = compute([slot(0, 30, 0.10), slot(20, 50, 0.30)],
            now_ts=T0, refill_start_ts=T0, window_hours=50 / 60.0)
check("overlap union minutes", r["covered_min"], 50.0)
check("overlap price uses added minutes only", r["price"], 0.18)

# Fully contained slot adds nothing.
r = compute([slot(0, 60, 0.10), slot(10, 20, 0.90)],
            now_ts=T0, refill_start_ts=T0, window_hours=1.0)
check("contained slot ignored", r["price"], 0.10)
check("contained slot flagged", r["slots_overlapping"], 1)


# -------------------------------------------------------- gaps, tolerance --
print("gaps and tolerance")

# 180-min window, 10-min hole -> 170 covered, outside the 5-min tolerance.
r = compute([slot(0, 60, 0.1), slot(70, 180, 0.1)],
            now_ts=T0, refill_start_ts=T0, window_hours=3.0)
check("gap covered minutes", r["covered_min"], 170.0)
check("gap fails coverage", r["coverage_ok"], False)

# Exactly 5 min short -> still OK (tolerance is inclusive).
r = compute([slot(0, 175, 0.1)], now_ts=T0, refill_start_ts=T0, window_hours=3.0)
check("exactly at tolerance passes", r["coverage_ok"], True)
check("tolerance covered", r["covered_min"], 175.0)

# 6 min short -> fails.
r = compute([slot(0, 174, 0.1)], now_ts=T0, refill_start_ts=T0, window_hours=3.0)
check("one minute past tolerance fails", r["coverage_ok"], False)

# Empty forecast.
r = compute([], now_ts=T0, refill_start_ts=T0, window_hours=3.0)
check("empty -> no price", r["price"], None)
check("empty -> not ok", r["coverage_ok"], False)
check("empty reason", r["reason"], "no_coverage")

# Invalid entries are counted, not silently dropped.
r = compute([slot(0, 180, 0.1), {"per_kwh": 0.2}, "garbage"],
            now_ts=T0, refill_start_ts=T0, window_hours=3.0)
check("invalid slots counted", r["slots_invalid"], 2)
check("valid slot still used", r["coverage_ok"], True)


# ------------------------------------------------------ window boundaries --
print("window construction")

# refill in the future: window is [refill, refill+3h], NOT starting at now.
r = compute([slot(m, m + 30, 0.1) for m in range(0, 600, 30)],
            now_ts=T0, refill_start_ts=T0 + 2 * HOUR, window_hours=3.0)
check("future refill window start", r["window_start"], T0 + 2 * HOUR)
check("future refill window end", r["window_end"], T0 + 5 * HOUR)
check("future refill covered", r["covered_min"], 180.0)

# refill in the PAST: window starts at now (max(refill, now)).
r = compute([slot(m, m + 30, 0.1) for m in range(0, 600, 30)],
            now_ts=T0 + 1 * HOUR, refill_start_ts=T0, window_hours=3.0)
check("past refill clamps to now", r["window_start"], T0 + 1 * HOUR)
check("past refill end unchanged", r["window_end"], T0 + 3 * HOUR)

# Slots partially outside get clipped, not dropped.
r = compute([slot(-30, 30, 0.1)], now_ts=T0, refill_start_ts=T0, window_hours=0.5)
check("leading clip", r["covered_min"], 30.0)

# horizon cap truncates the window.
r = compute([slot(m, m + 30, 0.1) for m in range(0, 600, 30)],
            now_ts=T0, refill_start_ts=T0, window_hours=3.0, horizon_cap_hours=1.0)
check("cap truncates end", r["window_end"], T0 + 1 * HOUR)
check("cap flagged", r["bounded_by"], "cap")
check("cap covered", r["covered_min"], 60.0)

# degenerate window
r = compute([], now_ts=T0, refill_start_ts=T0, window_hours=0.0)
check("zero window reason", r["reason"], "non_positive_window")

r = compute([], now_ts=T0, refill_start_ts=T0, window_hours="x")
check("bad input reason", r["reason"], "invalid_inputs")


# ------------------------------------------------------- current interval --
print("current interval")

# Amber's forecasts array excludes the in-flight interval; passing it in must
# cover the window's first minutes.
cur = slot(0, 30, 0.05)
r = compute([slot(30, 180, 0.20)], now_ts=T0, refill_start_ts=T0,
            window_hours=3.0, current=cur)
check("current interval covers window head", r["covered_min"], 180.0)
check("current interval included in price",
      r["price"], round((30 * 0.05 + 150 * 0.20) / 180.0, 4))

# without it, the head is missing
r = compute([slot(30, 180, 0.20)], now_ts=T0, refill_start_ts=T0, window_hours=3.0)
check("without current, head uncovered", r["covered_min"], 150.0)
check("without current, coverage fails", r["coverage_ok"], False)


# ----------------------------------------------------- hours_until_refill --
print("hours_until_refill")

# THE 6a FIX: current interval already eligible -> 0.0, not the next slot.
cur = slot(0, 30, 0.09)
h, sel, price, start = hours_until_refill(
    [slot(30, 60, 0.08)], now_ts=T0 + 5 * MIN, buy_limit=0.20,
    max_horizon_hours=24, current=cur)
check("eligible current -> 0.0 h", h, 0.0)
check("eligible current selector", sel, "current_interval")
check("eligible current price", price, 0.09)
check("eligible current start == now", start, T0 + 5 * MIN)

# current NOT eligible -> earliest future eligible slot
cur = slot(0, 30, 0.50)
h, sel, price, start = hours_until_refill(
    [slot(30, 60, 0.40), slot(60, 90, 0.08)], now_ts=T0, buy_limit=0.20,
    max_horizon_hours=24, current=cur)
check("dear current -> future slot", h, 1.0)
check("future slot selector", sel, "earliest_eligible")
check("future slot price", price, 0.08)
check("future slot start", start, T0 + 60 * MIN)

# nothing eligible -> capped
h, sel, price, start = hours_until_refill(
    [slot(30, 60, 0.90)], now_ts=T0, buy_limit=0.20, max_horizon_hours=24)
check("nothing eligible -> capped", sel, "capped")
check("capped hours", h, 24.0)
check("capped price None", price, None)

# past slots ignored
h, sel, price, start = hours_until_refill(
    [slot(-60, -30, 0.01), slot(60, 90, 0.10)], now_ts=T0, buy_limit=0.20,
    max_horizon_hours=24)
check("past cheap slot ignored", price, 0.10)
check("past cheap slot hours", h, 1.0)

# beyond horizon ignored
h, sel, price, start = hours_until_refill(
    [slot(60 * 30, 60 * 30 + 30, 0.01)], now_ts=T0, buy_limit=0.20,
    max_horizon_hours=24)
check("beyond horizon -> capped", sel, "capped")

# a slot already in progress and eligible, passed via `slots` not `current`,
# must clamp to now rather than report negative hours
h, sel, price, start = hours_until_refill(
    [slot(-10, 20, 0.05)], now_ts=T0, buy_limit=0.20, max_horizon_hours=24)
check("in-progress slot clamps to 0", h, 0.0)
check("in-progress slot start clamps", start, T0)


# ------------------------------------- external review 2026-07-31, P1 (a) --
# Freshness and input validity must be part of the gate, not decoration.
# A STALE BUT POPULATED forecast covers the window perfectly, so temporal
# coverage alone returned coverage_ok=true on data of any age.
print("validity: freshness and inputs")

full = [slot(0, 180, 0.10)]

r = compute(full, now_ts=T0, refill_start_ts=T0, window_hours=3.0)
check("no max age -> fresh by definition", r["forecast_fresh"], True)
check("no max age -> gate open", r["coverage_ok"], True)

r = compute(full, now_ts=T0, refill_start_ts=T0, window_hours=3.0,
            forecast_age_s=60, max_forecast_age_s=900)
check("fresh forecast passes", r["coverage_ok"], True)
check("fresh flag set", r["forecast_fresh"], True)

r = compute(full, now_ts=T0, refill_start_ts=T0, window_hours=3.0,
            forecast_age_s=3600, max_forecast_age_s=900)
check("stale forecast fails gate", r["coverage_ok"], False)
check("stale forecast flagged", r["forecast_fresh"], False)
check("stale reason", r["reason"], "forecast_stale")
check("stale still reports coverage truthfully", r["coverage_temporal_ok"], True)
check("stale still returns a price for diagnosis", r["price"], 0.10)

# exact boundary
r = compute(full, now_ts=T0, refill_start_ts=T0, window_hours=3.0,
            forecast_age_s=900, max_forecast_age_s=900)
check("age exactly at limit passes", r["forecast_fresh"], True)
r = compute(full, now_ts=T0, refill_start_ts=T0, window_hours=3.0,
            forecast_age_s=901, max_forecast_age_s=900)
check("one second over fails", r["forecast_fresh"], False)

# FAIL CLOSED: age unmeasurable while a limit is demanded
r = compute(full, now_ts=T0, refill_start_ts=T0, window_hours=3.0,
            forecast_age_s=None, max_forecast_age_s=900)
check("unknown age fails CLOSED", r["forecast_fresh"], False)
check("unknown age closes gate", r["coverage_ok"], False)
r = compute(full, now_ts=T0, refill_start_ts=T0, window_hours=3.0,
            forecast_age_s="garbage", max_forecast_age_s=900)
check("unparsable age fails CLOSED", r["forecast_fresh"], False)

# invalid knobs (e.g. an unavailable input_number that used to be silently
# defaulted to a plausible-looking number)
r = compute(full, now_ts=T0, refill_start_ts=T0, window_hours=3.0,
            inputs_valid=False)
check("invalid inputs fail gate", r["coverage_ok"], False)
check("invalid inputs flagged", r["inputs_valid"], False)
check("invalid inputs reason", r["reason"], "inputs_invalid")

# validity is reported even when coverage itself fails
r = compute([slot(0, 60, 0.10)], now_ts=T0, refill_start_ts=T0, window_hours=3.0,
            forecast_age_s=99999, max_forecast_age_s=900)
check("coverage failure still reports freshness", r["forecast_fresh"], False)
check("coverage failure names coverage first", r["reason"], "insufficient_coverage")


# ------------------------------------- external review 2026-07-31, P1 (b) --
# Partial overlaps were invisible and conflicting prices were resolved by
# input order. Demonstrated pre-fix: identical intervals priced 0.10 and 0.90
# returned whichever was listed first, with coverage_ok true.
print("overlap accounting and conflicts")

# identical duplicates, SAME price -> redundant, benign
dup = slot(0, 30, 0.10)
r = compute([dup, dict(dup)], now_ts=T0, refill_start_ts=T0, window_hours=0.5)
check("duplicate same price: no conflict", r["overlap_conflicts"], 0)
check("duplicate same price: gate stays open", r["coverage_ok"], True)
check("duplicate same price: overlap measured", r["overlap_min"], 30.0)
check("duplicate same price: price unchanged", r["price"], 0.10)

# identical duplicates, DIFFERENT price -> contradictory, must fail closed
r = compute([slot(0, 30, 0.10), slot(0, 30, 0.90)],
            now_ts=T0, refill_start_ts=T0, window_hours=0.5)
check("conflicting duplicate detected", r["overlap_conflicts"], 1)
check("conflicting duplicate fails gate", r["coverage_ok"], False)
check("conflicting duplicate reason", r["reason"], "overlap_conflict")

# ...and the verdict must not depend on input order
r_rev = compute([slot(0, 30, 0.90), slot(0, 30, 0.10)],
                now_ts=T0, refill_start_ts=T0, window_hours=0.5)
check("conflict verdict order-independent", r_rev["coverage_ok"], False)
check("conflict count order-independent", r_rev["overlap_conflicts"], 1)

# PARTIAL overlap with conflicting prices: previously reported 0 overlaps
r = compute([slot(0, 60, 0.10), slot(30, 90, 0.90)],
            now_ts=T0, refill_start_ts=T0, window_hours=1.5)
check("partial overlap minutes measured", r["overlap_min"], 30.0)
check("partial overlap conflict detected", r["overlap_conflicts"], 1)
check("partial overlap fails gate", r["coverage_ok"], False)
check("partial overlap coverage still truthful", r["covered_min"], 90.0)

# PARTIAL overlap, same price -> measured but benign
r = compute([slot(0, 60, 0.10), slot(30, 90, 0.10)],
            now_ts=T0, refill_start_ts=T0, window_hours=1.5)
check("partial overlap same price measured", r["overlap_min"], 30.0)
check("partial overlap same price no conflict", r["overlap_conflicts"], 0)
check("partial overlap same price gate open", r["coverage_ok"], True)

# abutting intervals are NOT overlaps
r = compute([slot(0, 30, 0.10), slot(30, 60, 0.90)],
            now_ts=T0, refill_start_ts=T0, window_hours=1.0)
check("abutting: no overlap minutes", r["overlap_min"], 0.0)
check("abutting: no conflict", r["overlap_conflicts"], 0)
check("abutting: gate open", r["coverage_ok"], True)
check("abutting: both priced", r["price"], 0.50)

# clean data is unaffected by any of this
r = compute([slot(m, m + 30, 0.10) for m in range(0, 180, 30)],
            now_ts=T0, refill_start_ts=T0, window_hours=3.0,
            forecast_age_s=30, max_forecast_age_s=900)
check("clean data: no overlap", r["overlap_min"], 0.0)
check("clean data: no conflict", r["overlap_conflicts"], 0)
check("clean data: gate open", r["coverage_ok"], True)
check("clean data: full coverage", r["covered_min"], 180.0)


# --------------------------------- re-review 2026-07-31 16:20, P1 (price) --
print("validity: current-price freshness")

full = [slot(0, 180, 0.10)]

r = compute(full, now_ts=T0, refill_start_ts=T0, window_hours=3.0,
            price_age_s=60, max_price_age_s=900)
check("fresh price passes", r["price_fresh"], True)
check("fresh price gate open", r["coverage_ok"], True)

r = compute(full, now_ts=T0, refill_start_ts=T0, window_hours=3.0,
            price_age_s=1800, max_price_age_s=900)
check("stale price fails gate", r["coverage_ok"], False)
check("stale price flagged", r["price_fresh"], False)
check("stale price reason", r["reason"], "price_stale")

r = compute(full, now_ts=T0, refill_start_ts=T0, window_hours=3.0,
            price_age_s=None, max_price_age_s=900)
check("unknown price age fails CLOSED", r["price_fresh"], False)

r = compute(full, now_ts=T0, refill_start_ts=T0, window_hours=3.0,
            price_age_s="junk", max_price_age_s=900)
check("unparsable price age fails CLOSED", r["price_fresh"], False)

r = compute(full, now_ts=T0, refill_start_ts=T0, window_hours=3.0)
check("no price limit demanded -> fresh", r["price_fresh"], True)

# forecast fresh but price stale must still close the gate
r = compute(full, now_ts=T0, refill_start_ts=T0, window_hours=3.0,
            forecast_age_s=10, max_forecast_age_s=900,
            price_age_s=99999, max_price_age_s=900)
check("fresh forecast + stale price -> closed", r["coverage_ok"], False)
check("fresh forecast still reported", r["forecast_fresh"], True)


# =========================================================================
# PERMANENT REGRESSION FIXTURE — 2026-07-17 13:01 AEST
# =========================================================================
# Required by the external re-review (2026-07-31 16:20), which found this in a
# full-July replay: a natural BRIDGE_SHORT Force Charge that the new refill
# semantics would have cancelled.
#
#   current interval eligible at $0.11 against a $0.20 buy limit
#     -> new hours_until_refill = 0.0   (CORRECT for pricing)
#     -> a bridge horizon of 0 h collapses bridge_required 79.5 -> 1.5 kWh
#     -> bridge status SHORT -> SURPLUS
#     -> the recovery Force Charge request is LOST, at 50% SoC, mid-recovery
#
# THE LESSON, in the reviewer's words:
#   "Arrival at a cheap interval is the start of replenishment, not proof that
#    replenishment is complete."
#
# hours_until_refill answers "when does cheap energy START" — right for locating
# the replacement-price window, WRONG as the bridge's survival horizon. The two
# questions only ever coincided while the refill was guaranteed to be in the
# future. Once the answer can legitimately be 0, they diverge completely.
#
# These assertions pin the pricing behaviour as correct AND record the hazard
# with real numbers, so anyone later "tidying up" by repointing the bridge at
# this sensor meets the counterexample instead of rediscovering it in production.
print("regression fixture: 2026-07-17 13:01 BRIDGE_SHORT")

JUL17_BUY_LIMIT = 0.20
jul17_current = slot(-4, 26, 0.11)          # in-flight, eligible
jul17_forecast = [slot(26, 56, 0.12)]
jul17_now = T0 + 1

h, sel, price, start = hours_until_refill(
    jul17_forecast, jul17_now, JUL17_BUY_LIMIT, 24.0, current=jul17_current)

check("jul17: refill is NOW (correct for pricing)", h, 0.0)
check("jul17: selector", sel, "current_interval")
check("jul17: refill price", price, 0.11)
check("jul17: window starts at now", start, jul17_now)

# The hazard, asserted numerically. LOAD_KW is implied by the recorded
# 79.5 kWh over the v3 24 h horizon.
JUL17_LOAD_KW = 79.5 / 24.0
jul17_required_v3 = JUL17_LOAD_KW * 24.0
jul17_required_new = JUL17_LOAD_KW * h

check("jul17: v3 horizon still demands a real reserve",
      round(jul17_required_v3, 1), 79.5)
check("jul17: refill-start horizon demands ~nothing",
      round(jul17_required_new, 1), 0.0)

JUL17_AVAILABLE = 25.22
check("jul17: v3 bridge is SHORT", jul17_required_v3 > JUL17_AVAILABLE, True)
check("jul17: refill-start horizon would flip it to SURPLUS",
      jul17_required_new > JUL17_AVAILABLE, False)

# The contract this fixture defends: pricing may use refill-start; the bridge
# may not. Step 6a is therefore scoped to the replacement PRICE only, and the
# engine deliberately exposes no bridge horizon at all.
check("engine exposes no bridge horizon (scope guard)",
      hasattr(sys.modules['brain4_replacement_engine'], 'bridge_horizon_hours'),
      False)


# ------------------- re-review 2026-07-31 17:13, P2: surface fault parity --
# The Python reference must fail closed on an unavailable CURRENT PRICE exactly
# as the Jinja candidate does (which requires has_value()). Previously the
# surface asked for the last USABLE row, so it could keep serving a good value
# while the entity was `unavailable` right now — the reference disagreeing with
# the candidate in precisely the failure it exists to model.
#
# brain4_replacement_shadow imports MySQLdb lazily (inside db_conn), so the
# module can be imported here and its row-selection logic tested with a stub.
print("surface: current-price fault parity")

import brain4_replacement_shadow as surface  # noqa: E402


class StubCursor:
    """Rows newest-first, as the real query returns them."""

    def __init__(self, rows):
        self.rows = rows
        self._result = None

    def execute(self, sql, params):
        skipping = "NOT IN ('unknown','unavailable','')" in sql
        for ts, state in self.rows:
            if skipping and state in ("unknown", "unavailable", ""):
                continue
            self._result = (ts, state, None)
            return
        self._result = None

    def fetchone(self):
        return self._result


# entity is unavailable NOW, but had a good value a minute ago
rows = [(2000.0, "unavailable"), (1940.0, "0.11")]

ts, state, _ = surface.latest(StubCursor(rows), "sensor.x", skip_unusable=True)
check("last-good mode returns the stale good value", state, "0.11")

ts, state, _ = surface.latest(StubCursor(rows), "sensor.x", skip_unusable=False)
check("actual-latest mode surfaces unavailability", state, "unavailable")
check("actual-latest mode returns the current timestamp", ts, 2000.0)
check("unavailable state is not a number -> invalid",
      surface.as_float(state, None), None)

# and when the entity is healthy both modes agree
healthy = [(2000.0, "0.09")]
_, a, _ = surface.latest(StubCursor(healthy), "sensor.x", skip_unusable=True)
_, b, _ = surface.latest(StubCursor(healthy), "sensor.x", skip_unusable=False)
check("healthy entity: both modes agree", (a, b), ("0.09", "0.09"))

# no rows at all
_, s, _ = surface.latest(StubCursor([]), "sensor.x", skip_unusable=False)
check("no rows -> None", s, None)


print()
print(f"{PASS} passed, {FAIL} failed")
sys.exit(1 if FAIL else 0)
