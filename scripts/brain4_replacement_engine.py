#!/usr/bin/env python3
"""Brain4 replacement-price engine — Step 6a.

Computes the expected replacement price as a MINUTE-WEIGHTED mean of forecast
import prices across the refill window, with coverage measured from the UNION
of clipped intervals.

Why this exists (defects in the v3 template it replaces):

  1. UNWEIGHTED MEAN. v3 averaged `per_kwh` over every slot whose `nem_date`
     fell in the window. Amber mixes 5-minute and 30-minute slots, so a 5-min
     slot carried the same weight as a 30-min one — up to 6x over-weighting of
     whichever slots happen to be short.

  2. NO COVERAGE GATE. If the forecast only partially covered the window, v3
     still returned a mean and presented it as authoritative. A window covered
     by one 5-min slot out of 180 minutes produced a confident number.

  3. DOUBLE COUNTING. v3 collected prices from any slot landing in the window
     with no overlap handling, so duplicated or overlapping entries silently
     skewed the mean and could make a sparse window look well covered.

  4. INTERVAL-END AS INSTANT. v3 tested `nem_date`, which is the interval END,
     as if it were the slot's position. A 30-min slot was therefore treated as
     occurring wholly at its end.

Coverage is deliberately computed from the union of CLIPPED intervals so that
duplicates and overlaps cannot satisfy the gate — they contribute no new
covered minutes. On failure the caller must fail every consumer closed
(replacement-risk gate blocks selling, arb_buy_ok false, ev_protect false).

Pure: no IO, no Home Assistant imports, no clock reads. The identical code
runs live, under the oracle tests and in the recorder replay.
"""

from datetime import datetime, timezone

SECONDS_PER_HOUR = 3600.0
DEFAULT_TOLERANCE_MIN = 5.0
# Two overlapping slots whose prices differ by more than this are treated as
# contradictory data, not redundant data. Amber publishes to 2dp; this sits an
# order of magnitude below that so genuine duplicates never trip it.
PRICE_EPSILON = 1e-6


# ---------------------------------------------------------------- parsing --

def parse_ts(value):
    """Epoch seconds or ISO8601 (accepts trailing 'Z') -> float epoch, or None."""
    if value is None:
        return None
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip()
    if not text:
        return None
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.timestamp()


def snap_minute(ts):
    """Amber starts intervals at :01 past (e.g. 06:45:01). Snap to the real
    boundary. Rounds to nearest minute so a :59-style end also lands right."""
    if ts is None:
        return None
    return float(round(ts / 60.0) * 60)


def normalise_slot(raw):
    """Forecast entry -> {start, end, price} on true minute boundaries.

    Prefers explicit start_time/end_time. Falls back to `duration` when only
    one endpoint is present. Returns None if the entry cannot be trusted --
    callers count those rather than guessing, because a guessed interval would
    contribute fake coverage."""
    if not isinstance(raw, dict):
        return None

    price = raw.get("per_kwh")
    if price is None:
        return None
    try:
        price = float(price)
    except (TypeError, ValueError):
        return None

    start = snap_minute(parse_ts(raw.get("start_time")))
    end = snap_minute(parse_ts(raw.get("end_time")))

    duration_min = raw.get("duration")
    try:
        duration_min = float(duration_min) if duration_min is not None else None
    except (TypeError, ValueError):
        duration_min = None

    if start is None and end is not None and duration_min:
        start = end - duration_min * 60.0
    if end is None and start is not None and duration_min:
        end = start + duration_min * 60.0

    # nem_date is the interval END in local time -- last resort only.
    if end is None:
        end = snap_minute(parse_ts(raw.get("nem_date")))
        if end is not None and start is None and duration_min:
            start = end - duration_min * 60.0

    if start is None or end is None or end <= start:
        return None

    return {"start": start, "end": end, "price": price}


# ------------------------------------------------------------ computation --

def compute(slots, now_ts, refill_start_ts, window_hours,
            horizon_cap_hours=None, tolerance_min=DEFAULT_TOLERANCE_MIN,
            current=None, forecast_age_s=None, max_forecast_age_s=None,
            inputs_valid=True, price_age_s=None, max_price_age_s=None):
    """Minute-weighted replacement price over [max(refill_start, now),
    refill_start + window_hours], both ends capped at now + horizon_cap_hours.

    `current` is the in-flight interval, passed separately because Amber's
    forecasts array EXCLUDES it. Without it a window starting now would be
    missing its own first slot.

    VALIDITY (external review 2026-07-31, P1). `coverage_ok` is the SINGLE flag
    consumers gate on and it now means "safe to use this price", requiring all
    of:
        coverage_temporal_ok  -- the window is actually covered by forecast;
        forecast_fresh        -- the forecast is not stale;
        price_fresh           -- the CURRENT price is not stale;
        inputs_valid          -- the numeric knobs were really present;
        no overlap conflict.

    `price_fresh` was added by the re-review (2026-07-31 16:20). The first pass
    only checked that the current price had a numeric value, never its age --
    yet the current interval is reconstructed from that price and, when it is at
    or below buy_limit, it also decides that the refill is NOW. A stale current
    price therefore propagates into both the price and the window. The live
    decision path is separately protected by `sensor.brain4_data_fresh` (15-min
    import-price check), but that is EXTERNAL to Step 6a; a gate that depends on
    a guard outside itself is not a fail-closed contract.
    Temporal coverage alone was not enough: a STALE BUT POPULATED forecast array
    covers the window perfectly and produced coverage_ok=true. Freshness fails
    CLOSED — if a max age is supplied but the actual age is unknown, the forecast
    is treated as stale, because "I could not measure it" must never read as
    "it is fine".

    Returns a dict; `price` is None when nothing covered the window. Callers
    must treat price None OR coverage_ok False as fail-closed.
    """
    result = {
        "price": None,
        "coverage_ok": False,
        "coverage_temporal_ok": False,
        "forecast_fresh": False,
        "price_fresh": False,
        "inputs_valid": bool(inputs_valid),
        "forecast_age_s": forecast_age_s,
        "price_age_s": price_age_s,
        "coverage_pct": 0.0,
        "covered_min": 0.0,
        "window_min": 0.0,
        "window_start": None,
        "window_end": None,
        "slots_used": 0,
        "slots_invalid": 0,
        "slots_overlapping": 0,
        "overlap_min": 0.0,
        "overlap_conflicts": 0,
        "bounded_by": "refill+window",
        "segments": [],
        "reason": None,
    }

    # Freshness is evaluated up front so it is reported even on early returns.
    def _fresh(age, max_age):
        """None max_age = no limit demanded. Otherwise an unknown or unparsable
        age is STALE: 'I could not measure it' must never read as 'it is fine'."""
        if max_age is None:
            return True
        try:
            return age is not None and float(age) <= float(max_age)
        except (TypeError, ValueError):
            return False

    result["forecast_fresh"] = _fresh(forecast_age_s, max_forecast_age_s)
    result["price_fresh"] = _fresh(price_age_s, max_price_age_s)

    try:
        now_ts = float(now_ts)
        refill_start_ts = float(refill_start_ts)
        window_hours = float(window_hours)
    except (TypeError, ValueError):
        result["reason"] = "invalid_inputs"
        return result

    if window_hours <= 0:
        result["reason"] = "non_positive_window"
        return result

    window_start = max(refill_start_ts, now_ts)
    window_end = refill_start_ts + window_hours * SECONDS_PER_HOUR

    if horizon_cap_hours is not None:
        try:
            cap_end = now_ts + float(horizon_cap_hours) * SECONDS_PER_HOUR
        except (TypeError, ValueError):
            cap_end = None
        if cap_end is not None and window_end > cap_end:
            window_end = cap_end
            result["bounded_by"] = "cap"
        if cap_end is not None and window_start > cap_end:
            window_start = cap_end
            result["bounded_by"] = "cap"

    result["window_start"] = window_start
    result["window_end"] = window_end

    if window_end <= window_start:
        result["reason"] = "degenerate_window"
        return result

    window_min = (window_end - window_start) / 60.0
    result["window_min"] = round(window_min, 3)

    pool = []
    candidates = list(slots or [])
    if current is not None:
        candidates.append(current)

    for raw in candidates:
        slot = normalise_slot(raw)
        if slot is None:
            result["slots_invalid"] += 1
            continue
        clipped_start = max(slot["start"], window_start)
        clipped_end = min(slot["end"], window_end)
        if clipped_end <= clipped_start:
            continue  # entirely outside the window; not a defect
        pool.append((clipped_start, clipped_end, slot["price"]))

    # Union pass. Sorted by start then end so the result is deterministic for
    # duplicates. The earlier interval claims any overlap; later ones
    # contribute only the minutes they add. Duplicates therefore add zero
    # coverage and cannot help satisfy the gate.
    #
    # OVERLAP ACCOUNTING (external review 2026-07-31, P1). Counting only slots
    # that were FULLY shadowed hid two real problems:
    #   * a PARTIAL overlap reported slots_overlapping = 0, so the replay's
    #     "zero overlaps in 30 days" could not see partial overlap at all;
    #   * where overlapping intervals disagree on price, the earlier one silently
    #     owned the shared minutes, so the answer depended on INPUT ORDER —
    #     demonstrated: identical intervals priced 0.10 and 0.90 returned 0.10 or
    #     0.90 depending purely on which was listed first, with coverage_ok true.
    # Now every overlapping minute is measured, and an overlap whose price
    # DISAGREES with the price already covering those minutes is a conflict that
    # fails closed. Identical duplicates stay benign — they are redundant data,
    # not contradictory data.
    pool.sort(key=lambda item: (item[0], item[1]))

    covered_min = 0.0
    weighted = 0.0
    frontier = window_start

    for clipped_start, clipped_end, price in pool:
        # Measure any intersection with already-covered ground, whether this
        # slot is fully shadowed or only partially.
        overlap_end = min(clipped_end, frontier)
        if overlap_end > clipped_start:
            overlap_minutes = (overlap_end - clipped_start) / 60.0
            result["overlap_min"] += overlap_minutes
            for seg in result["segments"]:
                if seg["start"] < overlap_end and seg["end"] > clipped_start:
                    if abs(seg["price"] - price) > PRICE_EPSILON:
                        result["overlap_conflicts"] += 1
                        break

        effective_start = max(clipped_start, frontier)
        if clipped_end <= effective_start:
            result["slots_overlapping"] += 1
            continue
        minutes = (clipped_end - effective_start) / 60.0
        covered_min += minutes
        weighted += minutes * price
        result["segments"].append({
            "start": effective_start,
            "end": clipped_end,
            "minutes": round(minutes, 3),
            "price": price,
        })
        frontier = clipped_end

    result["slots_used"] = len(result["segments"])
    result["overlap_min"] = round(result["overlap_min"], 3)
    result["covered_min"] = round(covered_min, 3)
    result["coverage_pct"] = round(covered_min / window_min * 100.0, 2) if window_min else 0.0

    if covered_min <= 0:
        result["reason"] = "no_coverage"
        return result

    result["price"] = round(weighted / covered_min, 4)
    result["coverage_temporal_ok"] = covered_min >= (window_min - float(tolerance_min))

    # Single combined gate. Every term must hold; each failure names itself, so
    # a false coverage_ok is always explainable from the payload alone.
    result["coverage_ok"] = (result["coverage_temporal_ok"]
                             and result["forecast_fresh"]
                             and result["price_fresh"]
                             and result["inputs_valid"]
                             and result["overlap_conflicts"] == 0)

    if not result["coverage_temporal_ok"]:
        result["reason"] = "insufficient_coverage"
    elif not result["inputs_valid"]:
        result["reason"] = "inputs_invalid"
    elif not result["forecast_fresh"]:
        result["reason"] = "forecast_stale"
    elif not result["price_fresh"]:
        result["reason"] = "price_stale"
    elif result["overlap_conflicts"]:
        result["reason"] = "overlap_conflict"
    return result


# ------------------------------------------------------- refill selection --

def hours_until_refill(slots, now_ts, buy_limit, max_horizon_hours,
                       current=None):
    """Hours until the earliest interval at or below buy_limit.

    Returns 0.0 when the CURRENT interval already qualifies -- the refill is
    happening now, so the replacement window must start now.

    The v3 template could not express this: Amber's forecasts array excludes
    the current interval, and it compared `nem_date` (the interval END), so an
    eligible current interval reported the time until the NEXT slot's end
    instead of 0.0. Verified live 2026-07-31: buy $0.09 against a $0.20 limit
    reported 0.12 h, not 0.0.

    Returns (hours, selector, refill_price, refill_start_ts).
    """
    try:
        now_ts = float(now_ts)
        buy_limit = float(buy_limit)
        max_horizon_hours = float(max_horizon_hours)
    except (TypeError, ValueError):
        return (None, "invalid_inputs", None, None)

    if current is not None:
        slot = normalise_slot(current)
        if slot and slot["start"] <= now_ts < slot["end"] and slot["price"] <= buy_limit:
            return (0.0, "current_interval", slot["price"], now_ts)

    best = None
    for raw in slots or []:
        slot = normalise_slot(raw)
        if slot is None or slot["price"] > buy_limit:
            continue
        if slot["end"] <= now_ts:
            continue
        start = max(slot["start"], now_ts)
        hours = (start - now_ts) / SECONDS_PER_HOUR
        if hours > max_horizon_hours:
            continue
        if best is None or start < best[0]:
            best = (start, hours, slot["price"])

    if best is None:
        return (max_horizon_hours, "capped", None,
                now_ts + max_horizon_hours * SECONDS_PER_HOUR)

    start, hours, price = best
    return (round(hours, 4), "earliest_eligible", price, start)
