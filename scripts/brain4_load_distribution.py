#!/usr/bin/env python3
"""Brain4 load-distribution shadow.

Reads Home Assistant's long-term Recorder statistics and emits a weighted load
distribution as JSON for a ``command_line`` sensor.  It is deliberately
read-only: the script performs SELECT queries only and has no Home Assistant
token or service-call path.

The model is intentionally small and auditable:

* native ``sensor.fox_load_power`` hourly means are integrated over historical
  windows matching the requested horizon;
* samples are weighted by recency, Southern-Hemisphere season proximity and
  weekday/weekend type;
* recent BOM observations lightly adjust weights for temperature and weather
  regime when matching history exists;
* P10/P50/P90 are emitted with sample counts and effective sample size so low
  confidence cannot look authoritative.

This is a shadow model.  It does not feed Brain4 decisions or actuation.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import statistics
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from typing import Any, Iterable


SECRETS = "/config/secrets.yaml"
LOAD_SENSOR = "sensor.fox_load_power"
WEATHER_ENTITY = "weather.moorooka"
DEFAULT_DAYS = 210
MAX_HOURS = 24.0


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


def weighted_quantile(values: Iterable[float], weights: Iterable[float], q: float) -> float:
    pairs = sorted((float(value), max(float(weight), 0.0)) for value, weight in zip(values, weights))
    pairs = [pair for pair in pairs if pair[1] > 0]
    if not pairs:
        raise ValueError("weighted_quantile requires positive weights")
    total = sum(weight for _value, weight in pairs)
    target = min(max(q, 0.0), 1.0) * total
    running = 0.0
    for value, weight in pairs:
        running += weight
        if running >= target:
            return value
    return pairs[-1][0]


def circular_day_distance(left: date, right: date) -> int:
    # Map both month/day pairs onto one leap-year calendar.  Comparing their
    # native day-of-year directly is off by one across leap/non-leap years.
    left_doy = date(2000, left.month, left.day).timetuple().tm_yday
    right_doy = date(2000, right.month, right.day).timetuple().tm_yday
    raw = abs(left_doy - right_doy)
    return min(raw, 366 - raw)


def season_name(month: int) -> str:
    if month in (12, 1, 2):
        return "summer"
    if month in (3, 4, 5):
        return "autumn"
    if month in (6, 7, 8):
        return "winter"
    return "spring"


def condition_family(value: str | None) -> str:
    condition = (value or "").lower()
    if any(token in condition for token in ("rain", "pour", "lightning", "hail")):
        return "wet"
    if any(token in condition for token in ("cloud", "fog")):
        return "cloudy"
    if any(token in condition for token in ("sun", "clear")):
        return "clear"
    return "other"


def integrate_history(
    profiles: dict[date, dict[int, float]],
    fallback: dict[int, float],
    anchor_date: date,
    start_pos: float,
    hours: float,
) -> tuple[float, float]:
    """Integrate a real historical sequence and return energy plus coverage.

    ``start_pos`` can run beyond midnight.  In that case the lookup advances to
    the following calendar date rather than wrapping into the anchor day's
    morning.  This distinction is essential for sunset-to-sunrise samples.
    """
    position = start_pos
    remaining = hours
    total = 0.0
    observed = 0.0
    guard = 0
    while remaining > 1e-9 and guard < 72:
        guard += 1
        absolute_hour = math.floor(position)
        day_offset, hour = divmod(absolute_hour, 24)
        sample_date = anchor_date + timedelta(days=day_offset)
        fraction_to_next = 1.0 - (position - absolute_hour)
        step = min(fraction_to_next if fraction_to_next > 1e-9 else 1.0, remaining)
        profile = profiles.get(sample_date, {})
        if hour in profile:
            kw = profile[hour]
            observed += step
        else:
            kw = fallback[hour]
        total += kw * step
        position += step
        remaining -= step
    return total, observed / hours if hours > 0 else 0.0


def effective_sample_size(weights: list[float]) -> float:
    total = sum(weights)
    squares = sum(weight * weight for weight in weights)
    return (total * total / squares) if squares > 0 else 0.0


def load_hourly_rows(cursor, days: int) -> tuple[datetime, dict[date, dict[int, float]]]:
    cursor.execute("SELECT NOW()")
    now = cursor.fetchone()[0]
    cursor.execute(
        """SELECT DATE(FROM_UNIXTIME(st.start_ts)),
                  HOUR(FROM_UNIXTIME(st.start_ts)), st.mean
           FROM statistics st
           JOIN statistics_meta sm ON sm.id = st.metadata_id
           WHERE sm.statistic_id = %s
             AND st.mean IS NOT NULL
             AND st.start_ts >= UNIX_TIMESTAMP(NOW() - INTERVAL %s DAY)
           ORDER BY st.start_ts""",
        (LOAD_SENSOR, days),
    )
    profiles: dict[date, dict[int, float]] = defaultdict(dict)
    for sample_date, hour, mean in cursor.fetchall():
        profiles[sample_date][int(hour)] = float(mean)
    return now, profiles


def latest_weather(cursor) -> tuple[float | None, str | None, int | None]:
    cursor.execute(
        """SELECT s.state,
                  JSON_UNQUOTE(JSON_EXTRACT(sa.shared_attrs, '$.temperature')),
                  TIMESTAMPDIFF(MINUTE, FROM_UNIXTIME(s.last_updated_ts), NOW())
           FROM states s
           JOIN states_meta sm ON sm.metadata_id = s.metadata_id
           LEFT JOIN state_attributes sa ON sa.attributes_id = s.attributes_id
           WHERE sm.entity_id = %s
           ORDER BY s.last_updated_ts DESC LIMIT 1""",
        (WEATHER_ENTITY,),
    )
    row = cursor.fetchone()
    if not row:
        return None, None, None
    try:
        temperature = float(row[1])
    except (TypeError, ValueError):
        temperature = None
    return temperature, str(row[0]), int(row[2]) if row[2] is not None else None


def historical_weather(cursor, hour: int, days: int = 35) -> dict[date, tuple[float, str]]:
    cursor.execute(
        """SELECT DATE(FROM_UNIXTIME(s.last_updated_ts)), s.state,
                  JSON_UNQUOTE(JSON_EXTRACT(sa.shared_attrs, '$.temperature'))
           FROM states s
           JOIN states_meta sm ON sm.metadata_id = s.metadata_id
           LEFT JOIN state_attributes sa ON sa.attributes_id = s.attributes_id
           WHERE sm.entity_id = %s
             AND s.last_updated_ts >= UNIX_TIMESTAMP(NOW() - INTERVAL %s DAY)
             AND HOUR(FROM_UNIXTIME(s.last_updated_ts)) = %s
           ORDER BY s.last_updated_ts""",
        (WEATHER_ENTITY, days, hour),
    )
    temperatures: dict[date, list[float]] = defaultdict(list)
    conditions: dict[date, list[str]] = defaultdict(list)
    for sample_date, condition, raw_temperature in cursor.fetchall():
        try:
            temperatures[sample_date].append(float(raw_temperature))
            conditions[sample_date].append(str(condition))
        except (TypeError, ValueError):
            continue
    result: dict[date, tuple[float, str]] = {}
    for sample_date, values in temperatures.items():
        family_counts = Counter(condition_family(value) for value in conditions[sample_date])
        result[sample_date] = (statistics.median(values), family_counts.most_common(1)[0][0])
    return result


def sample_weight(
    sample_date: date,
    target_date: date,
    current_temperature: float | None,
    current_condition: str | None,
    weather_history: dict[date, tuple[float, str]],
) -> tuple[float, bool]:
    age_days = max((target_date - sample_date).days, 0)
    recency = math.exp(-math.log(2) * age_days / 90.0)
    season_distance = circular_day_distance(sample_date, target_date)
    seasonal = math.exp(-0.5 * (season_distance / 60.0) ** 2)
    same_day_type = (sample_date.weekday() >= 5) == (target_date.weekday() >= 5)
    day_type = 1.0 if same_day_type else 0.65
    weather_weight = 1.0
    weather_used = False
    if current_temperature is not None and sample_date in weather_history:
        historical_temperature, historical_family = weather_history[sample_date]
        temperature_similarity = math.exp(-0.5 * ((historical_temperature - current_temperature) / 6.0) ** 2)
        family_similarity = 1.0 if historical_family == condition_family(current_condition) else 0.8
        # Keep weather as a light adjustment.  Local weather is informative for
        # household load, but the history is only recorder-retention depth.
        weather_weight = 0.55 + 0.45 * temperature_similarity * family_similarity
        weather_used = True
    return max(recency * seasonal * day_type * weather_weight, 1e-6), weather_used


def confidence_label(sample_count: int, effective_samples: float, weather_days: int) -> str:
    if sample_count >= 60 and effective_samples >= 30 and weather_days >= 10:
        return "medium"
    if sample_count >= 25 and effective_samples >= 12:
        return "building"
    return "low"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--hours", type=float, required=True)
    parser.add_argument("--start-offset-h", type=float, default=0.0)
    parser.add_argument("--days", type=int, default=DEFAULT_DAYS)
    args = parser.parse_args()

    output: dict[str, Any] = {
        "method": "weighted-historical-window-quantiles",
        "source": LOAD_SENSOR,
        "load_scope": "whole-site-including-ev",
        "ev_separation": "not-applied-fleet-history-not-physical-truth",
        "weather_source": WEATHER_ENTITY,
    }
    if not math.isfinite(args.hours) or args.hours <= 0:
        output.update(error=f"bad --hours: {args.hours!r}", window_p90_kwh=None)
        print(json.dumps(output, separators=(",", ":")))
        return 0
    if not math.isfinite(args.start_offset_h) or not 0 <= args.start_offset_h <= MAX_HOURS:
        output.update(error=f"bad --start-offset-h: {args.start_offset_h!r}", window_p90_kwh=None)
        print(json.dumps(output, separators=(",", ":")))
        return 0

    hours = min(args.hours, MAX_HOURS)
    try:
        connection = db_conn()
        cursor = connection.cursor()
        now, profiles = load_hourly_rows(cursor, args.days)
        current_temperature, current_condition, weather_age_min = latest_weather(cursor)
        weather_history = historical_weather(cursor, now.hour)
        cursor.close()
        connection.close()
    except Exception as exc:
        output.update(error=f"{type(exc).__name__}: {exc}", window_p90_kwh=None)
        print(json.dumps(output, separators=(",", ":")))
        return 0

    if not profiles:
        output.update(error="no long-term load statistics", window_p90_kwh=None)
        print(json.dumps(output, separators=(",", ":")))
        return 0

    hour_buckets: dict[int, list[float]] = defaultdict(list)
    for profile in profiles.values():
        for hour, value in profile.items():
            hour_buckets[hour].append(value)
    if len(hour_buckets) < 24:
        output.update(error=f"incomplete hour coverage: {len(hour_buckets)}/24", window_p90_kwh=None)
        print(json.dumps(output, separators=(",", ":")))
        return 0
    fallback = {hour: statistics.median(values) for hour, values in hour_buckets.items()}

    start_pos = (now.hour + now.minute / 60.0 + args.start_offset_h) % 24.0
    window_values: list[float] = []
    daily_values: list[float] = []
    weights: list[float] = []
    weather_used_count = 0
    target_date = now.date()
    # Exclude today: its hourly record is incomplete and would leak a partial
    # outcome into a forward-looking distribution.
    for sample_date, profile in sorted(profiles.items()):
        if sample_date >= target_date:
            continue
        window_energy, coverage = integrate_history(
            profiles, fallback, sample_date, start_pos, hours
        )
        daily_energy, daily_coverage = integrate_history(
            profiles, fallback, sample_date, 0.0, 24.0
        )
        if coverage < 0.80 or daily_coverage < 0.75:
            continue
        weight, weather_used = sample_weight(
            sample_date,
            target_date,
            current_temperature,
            current_condition,
            weather_history,
        )
        window_values.append(window_energy)
        daily_values.append(daily_energy)
        weights.append(weight)
        weather_used_count += int(weather_used)

    if len(window_values) < 10:
        output.update(
            error=f"insufficient complete historical windows: {len(window_values)}",
            window_p90_kwh=None,
            sample_days=len(window_values),
        )
        print(json.dumps(output, separators=(",", ":")))
        return 0

    effective_samples = effective_sample_size(weights)
    output.update(
        generated_at=now.isoformat(timespec="seconds"),
        season=season_name(now.month),
        window_hours=round(hours, 3),
        start_offset_h=round(args.start_offset_h, 3),
        start_hour=round(start_pos, 3),
        window_p10_kwh=round(weighted_quantile(window_values, weights, 0.10), 3),
        window_p50_kwh=round(weighted_quantile(window_values, weights, 0.50), 3),
        window_p90_kwh=round(weighted_quantile(window_values, weights, 0.90), 3),
        window_weighted_mean_kwh=round(sum(v * w for v, w in zip(window_values, weights)) / sum(weights), 3),
        daily_p10_kwh=round(weighted_quantile(daily_values, weights, 0.10), 3),
        daily_p50_kwh=round(weighted_quantile(daily_values, weights, 0.50), 3),
        daily_p90_kwh=round(weighted_quantile(daily_values, weights, 0.90), 3),
        sample_days=len(window_values),
        effective_sample_days=round(effective_samples, 1),
        weather_matched_days=weather_used_count,
        current_weather_temperature_c=current_temperature,
        current_weather_condition=current_condition,
        weather_age_min=weather_age_min,
        weather_weight="light",
        season_weight="circular-day-of-year",
        confidence=confidence_label(len(window_values), effective_samples, weather_used_count),
        hours_covered=len(hour_buckets),
        error=None,
    )
    print(json.dumps(output, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
