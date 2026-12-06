#!/usr/bin/env python3
"""Brain4 buy/sell price-likelihood shadow.

This SELECT-only engine combines two deliberately separate views:

* weighted historical actual prices from Recorder long-term statistics; and
* the latest Amber forecast, calibrated against the permanent
  ``amber_forecast_archive`` as that archive accumulates.

History is weighted by recency, Southern-Hemisphere season proximity and
weekday/weekend type.  Local weather is intentionally *not* applied to price:
Amber's market forecast already incorporates demand, renewable generation and
weather expectations, so applying Moorooka weather again would double-count a
weak proxy.  Weather belongs in the separate household-load shadow.

The script emits JSON for a ``command_line`` sensor.  It has no Home Assistant
token, service-call path or database mutation, and feeds no Brain4 decision.
"""

from __future__ import annotations

import argparse
import json
import math
import re
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from typing import Any, Iterable


SECRETS = "/config/secrets.yaml"
BUY_SENSOR = "sensor.amber_general_price"
SELL_SENSOR = "sensor.amber_feed_in_price"
PROFITABLE_SELL_SENSOR = "sensor.brain4_required_profitable_sell_price"
DEFAULT_DAYS = 240
DEFAULT_SELL_THRESHOLD = 0.15
MAX_HOURS = 48.0
# A current forecast older than this is not useful to a next-24-hour outlook.
# More importantly, keep the grouped lookup bounded as the permanent archive grows.
FORECAST_SNAPSHOT_LOOKBACK_HOURS = 48
# blend_probability caps forecast influence at 30 calibration days, so older
# residuals cannot alter that weighting and need not be read on every scan.
CALIBRATION_DAYS = 30


def db_conn():
    import MySQLdb
    import yaml
    from urllib.parse import unquote, urlparse

    url = yaml.safe_load(open(SECRETS, encoding="utf-8")).get("recorder_db_url")
    if not url:
        raise RuntimeError("no recorder_db_url in secrets.yaml")
    url = re.sub(r"^mysql\+[a-z]+://", "mysql://", url)
    parsed = urlparse(url)
    return MySQLdb.connect(
        host=parsed.hostname,
        port=parsed.port or 3306,
        user=unquote(parsed.username or ""),
        passwd=unquote(parsed.password or ""),
        db=(parsed.path or "/").lstrip("/"),
    )


def circular_day_distance(left: date, right: date) -> int:
    left_doy = date(2000, left.month, left.day).timetuple().tm_yday
    right_doy = date(2000, right.month, right.day).timetuple().tm_yday
    raw = abs(left_doy - right_doy)
    return min(raw, 366 - raw)


def sample_weight(sample_date: date, target_date: date) -> float:
    age_days = max((target_date - sample_date).days, 0)
    recency = math.exp(-math.log(2) * age_days / 120.0)
    seasonal = math.exp(-0.5 * (circular_day_distance(sample_date, target_date) / 70.0) ** 2)
    same_day_type = (sample_date.weekday() >= 5) == (target_date.weekday() >= 5)
    return max(recency * seasonal * (1.0 if same_day_type else 0.70), 1e-6)


def weighted_probability(events: Iterable[bool], weights: Iterable[float]) -> float:
    pairs = [(bool(event), max(float(weight), 0.0)) for event, weight in zip(events, weights)]
    total = sum(weight for _event, weight in pairs)
    if total <= 0:
        raise ValueError("weighted_probability requires positive weights")
    return sum(weight for event, weight in pairs if event) / total


def effective_sample_size(weights: list[float]) -> float:
    total = sum(weights)
    squares = sum(weight * weight for weight in weights)
    return (total * total / squares) if squares > 0 else 0.0


def horizon_bucket(minutes: int) -> str:
    if minutes <= 120:
        return "0_2h"
    if minutes <= 360:
        return "2_6h"
    if minutes <= 720:
        return "6_12h"
    return "12h_plus"


def calibrated_event_probability(
    predicted: float,
    threshold: float,
    residuals: list[float],
    direction: str,
) -> float | None:
    if not residuals:
        return None
    if direction == "below":
        hits = [predicted + residual <= threshold for residual in residuals]
    elif direction == "above":
        hits = [predicted + residual >= threshold for residual in residuals]
    else:
        raise ValueError(f"unknown direction: {direction}")
    return sum(hits) / len(hits)


def blend_probability(
    historical: float,
    calibrated: float | None,
    calibration_days: int,
) -> tuple[float, float]:
    """Blend forecast calibration cautiously while its archive is young."""
    if calibrated is None or calibration_days <= 0:
        return historical, 0.0
    forecast_weight = min(0.80, 0.25 + 0.55 * min(calibration_days, 30) / 30.0)
    return historical * (1.0 - forecast_weight) + calibrated * forecast_weight, forecast_weight


def load_actual_hourly(cursor, days: int) -> dict[str, dict[datetime, float]]:
    cursor.execute(
        """SELECT sm.statistic_id, FROM_UNIXTIME(st.start_ts), st.mean
           FROM statistics st
           JOIN statistics_meta sm ON sm.id = st.metadata_id
           WHERE sm.statistic_id IN (%s, %s)
             AND st.mean IS NOT NULL
             AND st.start_ts >= UNIX_TIMESTAMP(NOW() - INTERVAL %s DAY)
           ORDER BY st.start_ts""",
        (BUY_SENSOR, SELL_SENSOR, days),
    )
    rows: dict[str, dict[datetime, float]] = {"buy": {}, "sell": {}}
    for entity_id, timestamp, mean in cursor.fetchall():
        kind = "buy" if entity_id == BUY_SENSOR else "sell"
        rows[kind][timestamp.replace(minute=0, second=0, microsecond=0)] = float(mean)
    return rows


def historical_windows(
    actuals: dict[str, dict[datetime, float]],
    now: datetime,
    hours: float,
    days: int,
) -> tuple[list[float], list[float], list[float]]:
    buy_minima: list[float] = []
    sell_maxima: list[float] = []
    weights: list[float] = []
    whole_hours = max(1, math.ceil(hours))
    for days_ago in range(1, days + 1):
        anchor_date = now.date() - timedelta(days=days_ago)
        anchor = datetime.combine(anchor_date, datetime.min.time()).replace(hour=now.hour)
        timestamps = [anchor + timedelta(hours=offset) for offset in range(whole_hours)]
        buys = [actuals["buy"][stamp] for stamp in timestamps if stamp in actuals["buy"]]
        sells = [actuals["sell"][stamp] for stamp in timestamps if stamp in actuals["sell"]]
        required = max(1, math.ceil(whole_hours * 0.80))
        if len(buys) < required or len(sells) < required:
            continue
        buy_minima.append(min(buys))
        sell_maxima.append(max(sells))
        weights.append(sample_weight(anchor_date, now.date()))
    return buy_minima, sell_maxima, weights


def latest_numeric_state(cursor, entity_id: str) -> tuple[float | None, int | None]:
    cursor.execute(
        """SELECT s.state,
                  TIMESTAMPDIFF(MINUTE, FROM_UNIXTIME(s.last_updated_ts), NOW())
           FROM states s
           JOIN states_meta sm ON sm.metadata_id = s.metadata_id
           WHERE sm.entity_id = %s
             AND s.state NOT IN ('unknown', 'unavailable')
           ORDER BY s.last_updated_ts DESC LIMIT 1""",
        (entity_id,),
    )
    row = cursor.fetchone()
    if not row:
        return None, None
    try:
        return float(row[0]), int(row[1])
    except (TypeError, ValueError):
        return None, int(row[1]) if row[1] is not None else None


def latest_forecast(cursor, hours: float) -> dict[str, list[dict[str, Any]]]:
    cursor.execute(
        """SELECT a.kind, a.slot_ts, a.horizon_min, a.predicted_price, a.snapshot_ts
           FROM amber_forecast_archive a
           JOIN (
             SELECT kind, MAX(snapshot_ts) AS latest_snapshot
             FROM amber_forecast_archive
             WHERE snapshot_ts >= UTC_TIMESTAMP() - INTERVAL %s HOUR
             GROUP BY kind
           ) latest
             ON latest.kind = a.kind AND latest.latest_snapshot = a.snapshot_ts
           WHERE a.slot_ts >= UTC_TIMESTAMP() - INTERVAL 10 MINUTE
             AND a.slot_ts <= UTC_TIMESTAMP() + INTERVAL %s HOUR
           ORDER BY a.kind, a.slot_ts""",
        (FORECAST_SNAPSHOT_LOOKBACK_HOURS, int(math.ceil(hours))),
    )
    result: dict[str, list[dict[str, Any]]] = {"buy": [], "sell": []}
    for kind, slot_ts, horizon_min, price, snapshot_ts in cursor.fetchall():
        result[str(kind)].append(
            {
                "slot_ts": slot_ts,
                "horizon_min": int(horizon_min),
                "price": float(price),
                "snapshot_ts": snapshot_ts,
            }
        )
    return result


def calibration_residuals(
    cursor, days: int = CALIBRATION_DAYS
) -> tuple[dict[str, dict[str, list[float]]], int]:
    cursor.execute(
        """SELECT p.kind, p.horizon_min,
                  CAST(actual.actual_price AS DECIMAL(9,5)) - p.predicted_price AS residual,
                  DATE(p.slot_ts)
           FROM amber_forecast_archive p
           JOIN (
             SELECT kind, snapshot_ts, MAX(actual_now) AS actual_price
             FROM amber_forecast_archive
             WHERE actual_now IS NOT NULL
               AND snapshot_ts >= UTC_TIMESTAMP() - INTERVAL %s DAY
               AND ABS(TIMESTAMPDIFF(MINUTE, slot_ts, snapshot_ts)) <= 10
             GROUP BY kind, snapshot_ts
           ) actual
             ON actual.kind = p.kind
            AND ABS(TIMESTAMPDIFF(MINUTE, p.slot_ts, actual.snapshot_ts)) <= 10
           WHERE p.horizon_min >= 30
             AND p.snapshot_ts >= UTC_TIMESTAMP() - INTERVAL %s DAY""",
        (days, days),
    )
    residuals: dict[str, dict[str, list[float]]] = {
        "buy": defaultdict(list),
        "sell": defaultdict(list),
    }
    dates: set[date] = set()
    for kind, horizon_min, residual, slot_date in cursor.fetchall():
        if residual is None:
            continue
        residuals[str(kind)][horizon_bucket(int(horizon_min))].append(float(residual))
        dates.add(slot_date)
    return residuals, len(dates)


def confidence_label(sample_days: int, effective_days: float, calibration_days: int) -> str:
    if sample_days >= 120 and effective_days >= 50 and calibration_days >= 30:
        return "high"
    if sample_days >= 60 and effective_days >= 30 and calibration_days >= 14:
        return "medium"
    if sample_days >= 20 and effective_days >= 12:
        return "building"
    return "low"


def pct(value: float | None) -> float | None:
    return round(value * 100.0, 1) if value is not None else None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--hours", type=float, default=24.0)
    parser.add_argument("--days", type=int, default=DEFAULT_DAYS)
    args = parser.parse_args()
    output: dict[str, Any] = {
        "method": "season-recency-daytype-weighted-actuals-plus-calibrated-amber",
        "buy_source": BUY_SENSOR,
        "sell_source": SELL_SENSOR,
        "forecast_source": "amber_forecast_archive",
        "local_weather_weight": "none-avoids-double-counting-amber-forecast",
    }
    if not math.isfinite(args.hours) or not 1 <= args.hours <= MAX_HOURS:
        output.update(error=f"bad --hours: {args.hours!r}", profitable_sell_probability_pct=None)
        print(json.dumps(output, separators=(",", ":")))
        return 0

    try:
        connection = db_conn()
        cursor = connection.cursor()
        cursor.execute("SELECT NOW()")
        now = cursor.fetchone()[0]
        actuals = load_actual_hourly(cursor, args.days)
        sell_threshold, sell_threshold_age_min = latest_numeric_state(cursor, PROFITABLE_SELL_SENSOR)
        if sell_threshold is None or not -1 <= sell_threshold <= 2:
            sell_threshold = DEFAULT_SELL_THRESHOLD
            sell_threshold_source = "fallback"
        else:
            sell_threshold_source = PROFITABLE_SELL_SENSOR
        forecast = latest_forecast(cursor, args.hours)
        residuals, calibration_days = calibration_residuals(cursor)
        cursor.close()
        connection.close()
    except Exception as exc:
        output.update(error=f"{type(exc).__name__}: {exc}", profitable_sell_probability_pct=None)
        print(json.dumps(output, separators=(",", ":")))
        return 0

    buy_minima, sell_maxima, weights = historical_windows(actuals, now, args.hours, args.days)
    if len(weights) < 10:
        output.update(
            error=f"insufficient complete historical windows: {len(weights)}",
            profitable_sell_probability_pct=None,
            historical_sample_days=len(weights),
        )
        print(json.dumps(output, separators=(",", ":")))
        return 0

    historical_buy_10 = weighted_probability((value <= 0.10 for value in buy_minima), weights)
    historical_buy_15 = weighted_probability((value <= 0.15 for value in buy_minima), weights)
    historical_sell_profitable = weighted_probability(
        (value >= sell_threshold for value in sell_maxima), weights
    )
    historical_sell_25 = weighted_probability((value >= 0.25 for value in sell_maxima), weights)

    buy_extreme = min(forecast["buy"], key=lambda row: row["price"], default=None)
    sell_extreme = max(forecast["sell"], key=lambda row: row["price"], default=None)
    calibrated_buy_10 = None
    calibrated_sell_profitable = None
    buy_calibration_n = 0
    sell_calibration_n = 0
    if buy_extreme:
        bucket = horizon_bucket(buy_extreme["horizon_min"])
        bucket_residuals = residuals["buy"].get(bucket, [])
        buy_calibration_n = len(bucket_residuals)
        calibrated_buy_10 = calibrated_event_probability(
            buy_extreme["price"], 0.10, bucket_residuals, "below"
        )
    if sell_extreme:
        bucket = horizon_bucket(sell_extreme["horizon_min"])
        bucket_residuals = residuals["sell"].get(bucket, [])
        sell_calibration_n = len(bucket_residuals)
        calibrated_sell_profitable = calibrated_event_probability(
            sell_extreme["price"], sell_threshold, bucket_residuals, "above"
        )

    buy_blended, buy_forecast_weight = blend_probability(
        historical_buy_10, calibrated_buy_10, calibration_days
    )
    sell_blended, sell_forecast_weight = blend_probability(
        historical_sell_profitable, calibrated_sell_profitable, calibration_days
    )
    effective_days = effective_sample_size(weights)
    snapshots = [row["snapshot_ts"] for kind in forecast.values() for row in kind]
    forecast_snapshot = max(snapshots) if snapshots else None
    forecast_age_min = (
        round(
            (datetime.now(timezone.utc).replace(tzinfo=None) - forecast_snapshot).total_seconds()
            / 60.0,
            1,
        )
        if forecast_snapshot
        else None
    )

    output.update(
        generated_at=now.isoformat(timespec="seconds"),
        window_hours=round(args.hours, 1),
        historical_sample_days=len(weights),
        historical_effective_days=round(effective_days, 1),
        historical_buy_below_10c_probability_pct=pct(historical_buy_10),
        historical_buy_below_15c_probability_pct=pct(historical_buy_15),
        historical_sell_profitable_probability_pct=pct(historical_sell_profitable),
        historical_sell_above_25c_probability_pct=pct(historical_sell_25),
        historical_buy_min_median_aud_per_kwh=round(sorted(buy_minima)[len(buy_minima) // 2], 4),
        historical_sell_max_median_aud_per_kwh=round(sorted(sell_maxima)[len(sell_maxima) // 2], 4),
        profitable_sell_threshold_aud_per_kwh=round(sell_threshold, 4),
        profitable_sell_threshold_source=sell_threshold_source,
        profitable_sell_threshold_age_min=sell_threshold_age_min,
        forecast_buy_min_aud_per_kwh=round(buy_extreme["price"], 4) if buy_extreme else None,
        forecast_buy_min_at_utc=buy_extreme["slot_ts"].isoformat() if buy_extreme else None,
        forecast_sell_max_aud_per_kwh=round(sell_extreme["price"], 4) if sell_extreme else None,
        forecast_sell_max_at_utc=sell_extreme["slot_ts"].isoformat() if sell_extreme else None,
        forecast_snapshot_utc=forecast_snapshot.isoformat() if forecast_snapshot else None,
        forecast_age_min=forecast_age_min,
        forecast_buy_slots=len(forecast["buy"]),
        forecast_sell_slots=len(forecast["sell"]),
        calibrated_buy_below_10c_probability_pct=pct(calibrated_buy_10),
        calibrated_sell_profitable_probability_pct=pct(calibrated_sell_profitable),
        buy_calibration_samples=buy_calibration_n,
        sell_calibration_samples=sell_calibration_n,
        calibration_days=calibration_days,
        buy_forecast_weight_pct=round(buy_forecast_weight * 100.0, 1),
        sell_forecast_weight_pct=round(sell_forecast_weight * 100.0, 1),
        buy_below_10c_probability_pct=pct(buy_blended),
        profitable_sell_probability_pct=pct(sell_blended),
        confidence=confidence_label(len(weights), effective_days, calibration_days),
        error=None,
    )
    print(json.dumps(output, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
