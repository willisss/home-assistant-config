#!/usr/bin/env python3
"""Step 6a shadow surface — emits the minute-weighted replacement price.

INERT. Feeds no live decision. Runs the oracle-tested engine
(`brain4_replacement_engine.py`) against live inputs so its output can be
compared against the incumbent v3 template sensor before any cutover.

Reads inputs from the recorder DB (SELECT-only, no HA API token), mirroring
`brain4_ranked_engine.py`. Emits `last_update` so the sensor can carry the
ledger's staleness-guard pattern: a command_line sensor cannot tell you its
producer died, so availability must key off a timestamp INSIDE the payload.
"""

import json
import re
import sys
import time

sys.path.insert(0, "/config/scripts")
from brain4_replacement_engine import (  # noqa: E402
    compute, hours_until_refill, normalise_slot,
)

SECRETS = "/config/secrets.yaml"

FORECAST_ENTITY = "sensor.amber_general_forecast"
PRICE_ENTITY = "sensor.amber_general_price"
LIVE_V3_ENTITY = "sensor.brain4_expected_replacement_price"

DEFAULTS = {
    "input_number.brain4_buy_limit": 0.20,
    "input_number.brain4_replacement_refill_window_hours": 3.0,
    "input_number.brain4_replacement_horizon_hours": 24.0,
    "input_number.brain4_max_refill_horizon_h": 24.0,
    "input_number.brain4_forecast_max_age_min": 180.0,
    # current-price age limit — same knob the live data_fresh gate uses
    "input_number.brain4_data_max_age_min": 15.0,
}


def db_conn():
    import yaml
    import MySQLdb
    from urllib.parse import urlparse, unquote
    url = yaml.safe_load(open(SECRETS)).get("recorder_db_url")
    if not url:
        raise RuntimeError("no recorder_db_url")
    url = re.sub(r"^mysql\+[a-z]+://", "mysql://", url)
    p = urlparse(url)
    return MySQLdb.connect(host=p.hostname, port=p.port or 3306,
                           user=unquote(p.username or ""),
                           passwd=unquote(p.password or ""),
                           db=(p.path or "/").lstrip("/"))


def latest(cur, entity, skip_unusable=True):
    """Most recent recorder row for `entity`.

    `skip_unusable=True` returns the last GOOD value, skipping
    unknown/unavailable. That is right for the forecast (whose age is then
    enforced separately) but WRONG for validity checks: re-review 2026-07-31
    found the knob loop using it, so a helper that is unavailable RIGHT NOW
    still yielded an older good value and left `inputs_valid = true`. Forecasts
    had a source-age guard; knobs had none.

    `skip_unusable=False` returns the actual latest row whatever its state, so
    a caller can see present unavailability rather than a stale good value.
    """
    if skip_unusable:
        sql = """SELECT s.last_updated_ts, s.state, sa.shared_attrs
                 FROM states s JOIN states_meta sm ON sm.metadata_id = s.metadata_id
                 LEFT JOIN state_attributes sa ON sa.attributes_id = s.attributes_id
                 WHERE sm.entity_id = %s AND s.state NOT IN ('unknown','unavailable','')
                 ORDER BY s.last_updated_ts DESC LIMIT 1"""
    else:
        sql = """SELECT s.last_updated_ts, s.state, sa.shared_attrs
                 FROM states s JOIN states_meta sm ON sm.metadata_id = s.metadata_id
                 LEFT JOIN state_attributes sa ON sa.attributes_id = s.attributes_id
                 WHERE sm.entity_id = %s
                 ORDER BY s.last_updated_ts DESC LIMIT 1"""
    cur.execute(sql, (entity,))
    row = cur.fetchone()
    if not row:
        return None, None, {}
    ts, state, attrs = row
    try:
        attrs = json.loads(attrs) if attrs else {}
    except (TypeError, json.JSONDecodeError):
        attrs = {}
    return float(ts), state, attrs


def as_float(value, default):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def emit(payload):
    payload["last_update"] = int(time.time())
    print(json.dumps(payload))
    sys.exit(0)


def main():
    now_ts = time.time()
    out = {
        "status": "ok", "reason": "ok", "shadow_only": True,
        "feeds_decision": False,
    }

    try:
        conn = db_conn()
    except Exception as exc:  # noqa: BLE001 - surface, never crash the sensor
        emit({**out, "status": "error", "reason": f"db:{type(exc).__name__}",
              "price": None, "coverage_ok": False})

    try:
        cur = conn.cursor()
        # Forecast keeps last-good (its age is enforced separately).
        fc_ts, _, fc_attrs = latest(cur, FORECAST_ENTITY)
        # Current price must use the ACTUAL latest row. With last-good it could
        # keep serving a usable value for up to brain4_data_max_age_min while
        # sensor.amber_general_price was `unavailable` right now, publishing
        # price_fresh / inputs_valid / coverage_ok as true — whereas the Jinja
        # candidate requires has_value() and fails closed immediately. That is a
        # fault-parity gap: the reference would disagree with the candidate in
        # exactly the failure it exists to model. Re-review 2026-07-31 17:13, P2.
        pr_ts, pr_state, pr_attrs = latest(cur, PRICE_ENTITY, skip_unusable=False)
        v3_ts, v3_state, _ = latest(cur, LIVE_V3_ENTITY)
        # Track whether each knob was REALLY present. Silently substituting a
        # plausible default in a decision-critical path hides input failure —
        # external review 2026-07-31, P1. The default still applies so the
        # payload stays renderable, but inputs_valid goes false and the
        # combined gate closes.
        # skip_unusable=False: judge validity on the CURRENT row, so an
        # unavailable helper cannot hide behind an older good value.
        knobs = {}
        knobs_valid = True
        missing_knobs = []
        for entity, fallback in DEFAULTS.items():
            _, state, _ = latest(cur, entity, skip_unusable=False)
            value = as_float(state, None)
            if value is None:
                knobs_valid = False
                missing_knobs.append(entity)
                value = fallback
            knobs[entity] = value
    finally:
        try:
            conn.close()
        except Exception:  # noqa: BLE001
            pass

    slots = (fc_attrs or {}).get("forecasts") or []
    if not slots or fc_ts is None:
        emit({**out, "status": "degraded", "reason": "no_forecast",
              "price": None, "coverage_ok": False})

    cur_price = as_float(pr_state, None)
    if cur_price is None:
        emit({**out, "status": "degraded", "reason": "no_current_price",
              "price": None, "coverage_ok": False})

    buy_limit = knobs["input_number.brain4_buy_limit"]
    window_h = knobs["input_number.brain4_replacement_refill_window_hours"]
    cap_h = knobs["input_number.brain4_replacement_horizon_hours"]
    max_refill_h = knobs["input_number.brain4_max_refill_horizon_h"]

    # Amber's forecasts array EXCLUDES the in-flight interval. Reconstruct it
    # from the current-price entity, bounded by where the forecast begins.
    valid = [normalise_slot(s) for s in slots]
    valid = [v for v in valid if v]
    if not valid:
        emit({**out, "status": "degraded", "reason": "no_valid_slots",
              "price": None, "coverage_ok": False})
    first_start = min(v["start"] for v in valid)
    duration = as_float((pr_attrs or {}).get("duration"), 5.0) or 5.0
    current = {
        "start_time": first_start - duration * 60,
        "end_time": first_start,
        "per_kwh": cur_price,
        "duration": duration,
    }

    # If the clock has already passed the forecast head, the reconstructed
    # in-flight interval is stale; fall back to no-current rather than pretend.
    if not (current["start_time"] <= now_ts < current["end_time"]):
        current_for_refill = None
        current_for_window = None
        out["current_interval_used"] = False
    else:
        current_for_refill = current
        current_for_window = current
        out["current_interval_used"] = True

    # `latest()` deliberately skips unknown/unavailable rows, which means it can
    # return an indefinitely old last-good forecast that still looks complete.
    # Age is therefore measured from the SOURCE row's timestamp and enforced,
    # not merely published — external review 2026-07-31, P1.
    forecast_age_s = round(now_ts - fc_ts, 1) if fc_ts else None
    max_forecast_age_s = knobs["input_number.brain4_forecast_max_age_min"] * 60.0
    price_age_s = round(now_ts - pr_ts, 1) if pr_ts else None
    max_price_age_s = knobs["input_number.brain4_data_max_age_min"] * 60.0

    hours, selector, refill_price, refill_start = hours_until_refill(
        slots, now_ts, buy_limit, max_refill_h, current=current_for_refill)

    result = compute(slots, now_ts, refill_start, window_h,
                     horizon_cap_hours=cap_h, current=current_for_window,
                     forecast_age_s=forecast_age_s,
                     max_forecast_age_s=max_forecast_age_s,
                     price_age_s=price_age_s,
                     max_price_age_s=max_price_age_s,
                     inputs_valid=knobs_valid)

    out.update({
        "price": result["price"],
        "coverage_ok": result["coverage_ok"],
        "coverage_temporal_ok": result["coverage_temporal_ok"],
        "forecast_fresh": result["forecast_fresh"],
        "price_fresh": result["price_fresh"],
        "inputs_valid": result["inputs_valid"],
        "missing_knobs": missing_knobs,
        "max_forecast_age_s": max_forecast_age_s,
        "price_age_s": price_age_s,
        "max_price_age_s": max_price_age_s,
        "coverage_pct": result["coverage_pct"],
        "covered_min": result["covered_min"],
        "window_min": result["window_min"],
        "slots_used": result["slots_used"],
        "slots_overlapping": result["slots_overlapping"],
        "overlap_min": result["overlap_min"],
        "overlap_conflicts": result["overlap_conflicts"],
        "slots_invalid": result["slots_invalid"],
        "bounded_by": result["bounded_by"],
        "compute_reason": result["reason"],
        "hours_until_refill": hours,
        "refill_selector": selector,
        "refill_price": refill_price,
        "buy_limit": buy_limit,
        "window_hours": window_h,
        "current_buy_price": cur_price,
        "forecast_age_s": round(now_ts - fc_ts, 1) if fc_ts else None,
        "slot_count": len(slots),
        "live_v3_price": as_float(v3_state, None),
        "live_v3_age_s": round(now_ts - v3_ts, 1) if v3_ts else None,
    })

    v3 = out["live_v3_price"]
    out["delta_vs_v3"] = (round(result["price"] - v3, 4)
                          if (result["price"] is not None and v3 is not None)
                          else None)

    # Surface the engine's EXACT reason. This previously rewrote every gate
    # failure to "insufficient_coverage" — so a stale forecast, invalid inputs
    # or a conflicting overlap all reported a coverage problem that did not
    # exist, sending anyone debugging it to the wrong place. Re-review
    # 2026-07-31, P2.
    if result["price"] is None:
        out["status"] = "degraded"
        out["reason"] = result["reason"] or "no_price"
    elif not result["coverage_ok"]:
        out["status"] = "attention"
        out["reason"] = result["reason"] or "gate_closed"

    emit(out)


if __name__ == "__main__":
    main()
