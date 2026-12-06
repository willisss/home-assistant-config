#!/usr/bin/env python3
"""Brain4 conservative solar-sufficiency and midday-insurance shadow.

The engine estimates whether the battery can cover the rest of daylight and the
following night when solar disappoints.  It combines:

* Solcast's remaining P10/P50/P90 curve;
* 30-day forecast-vs-actual calibration, bootstrapped from Recorder;
* today's measured forecast-capture ratio and recent forecast revisions;
* historical P50/P90 daylight load plus the existing night-load distribution;
* battery energy/headroom, hard floor, safety buffer and Amber ranked prices.

It emits JSON only.  All SQL in this engine is SELECT-only, it has no Home
Assistant token/service path, and its recommendation is never consumed by live
Brain4 or EV control.
"""

from __future__ import annotations

import json
import math
import re
import statistics
from collections import defaultdict
from datetime import date, datetime, time, timedelta, timezone
from typing import Any, Iterable


SECRETS = "/config/secrets.yaml"
SOLCAST_FILE = "/config/solcast_solar/solcast.json"
SOLCAST_TODAY = "sensor.solcast_pv_forecast_forecast_today"
SOLCAST_TOMORROW = "sensor.solcast_pv_forecast_forecast_tomorrow"
SOLAR_ACTUAL = "sensor.fox_solar_energy_today"
LOAD_SENSOR = "sensor.fox_load_power"
WEATHER_ENTITY = "weather.moorooka"
LOCAL_TZ = timezone(timedelta(hours=10))
SOLAR_SLOT_HOURS = 0.5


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


def clamp(value: float, low: float, high: float) -> float:
    return min(max(float(value), low), high)


def weighted_quantile(values: Iterable[float], weights: Iterable[float], q: float) -> float:
    pairs = sorted(
        (float(value), max(float(weight), 0.0)) for value, weight in zip(values, weights)
    )
    pairs = [pair for pair in pairs if pair[1] > 0]
    if not pairs:
        raise ValueError("weighted_quantile requires positive weights")
    target = clamp(q, 0.0, 1.0) * sum(weight for _value, weight in pairs)
    running = 0.0
    for value, weight in pairs:
        running += weight
        if running >= target:
            return value
    return pairs[-1][0]


def circular_day_distance(left: date, right: date) -> int:
    left_doy = date(2000, left.month, left.day).timetuple().tm_yday
    right_doy = date(2000, right.month, right.day).timetuple().tm_yday
    raw = abs(left_doy - right_doy)
    return min(raw, 366 - raw)


def sample_weight(sample_date: date, target_date: date, half_life: float = 90.0) -> float:
    age = max((target_date - sample_date).days, 0)
    recency = math.exp(-math.log(2) * age / half_life)
    season = math.exp(-0.5 * (circular_day_distance(sample_date, target_date) / 65.0) ** 2)
    same_day_type = (sample_date.weekday() >= 5) == (target_date.weekday() >= 5)
    return max(recency * season * (1.0 if same_day_type else 0.7), 1e-6)


def effective_sample_size(weights: list[float]) -> float:
    total = sum(weights)
    squares = sum(weight * weight for weight in weights)
    return total * total / squares if squares > 0 else 0.0


def condition_family(value: str | None) -> str:
    condition = (value or "").lower()
    if any(token in condition for token in ("rain", "pour", "lightning", "hail")):
        return "wet"
    if any(token in condition for token in ("cloud", "fog")):
        return "cloudy"
    if any(token in condition for token in ("sun", "clear")):
        return "clear"
    return "other"


def parse_json(raw: Any) -> dict[str, Any]:
    if not raw:
        return {}
    if isinstance(raw, dict):
        return raw
    return json.loads(raw)


def load_solcast_file(target_date: date) -> tuple[dict[str, Any], datetime]:
    with open(SOLCAST_FILE, encoding="utf-8") as handle:
        payload = json.load(handle)
    updated = datetime.fromisoformat(str(payload["last_updated"]))
    updated = updated if updated.tzinfo else updated.replace(tzinfo=timezone.utc)
    slots: list[dict[str, Any]] = []
    for site in payload.get("siteinfo", {}).values():
        for slot in site.get("forecasts", []):
            slot_start = parse_slot_start(slot)
            if slot_start and slot_start.astimezone(LOCAL_TZ).date() == target_date:
                slots.append(slot)
    return {"detailedForecast": slots}, updated.astimezone(LOCAL_TZ)


def latest_record(cursor, entity_id: str) -> dict[str, Any] | None:
    cursor.execute(
        """SELECT s.state, s.last_updated_ts, sa.shared_attrs,
                  TIMESTAMPDIFF(MINUTE, FROM_UNIXTIME(s.last_updated_ts), NOW())
           FROM states s
           JOIN states_meta sm ON sm.metadata_id = s.metadata_id
           LEFT JOIN state_attributes sa ON sa.attributes_id = s.attributes_id
           WHERE sm.entity_id = %s
           ORDER BY s.last_updated_ts DESC LIMIT 1""",
        (entity_id,),
    )
    row = cursor.fetchone()
    if not row:
        return None
    return {
        "state": row[0],
        "updated_epoch": float(row[1]),
        "attributes": parse_json(row[2]),
        "age_min": int(row[3]) if row[3] is not None else None,
    }


def numeric(record: dict[str, Any] | None, fallback: float | None = None) -> float | None:
    try:
        if record is None or record.get("state") in ("unknown", "unavailable", "none", ""):
            return fallback
        return float(record["state"])
    except (TypeError, ValueError):
        return fallback


def parse_slot_start(slot: dict[str, Any]) -> datetime | None:
    try:
        parsed = datetime.fromisoformat(str(slot["period_start"]))
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=LOCAL_TZ)
    except (KeyError, TypeError, ValueError):
        return None


def parse_datetime(value: Any) -> datetime | None:
    """Parse an HA datetime attribute without assuming Recorder retained it."""
    if isinstance(value, (int, float)):
        try:
            return datetime.fromtimestamp(float(value), timezone.utc)
        except (OverflowError, OSError, ValueError):
            return None
    if not isinstance(value, str) or not value:
        return None
    try:
        parsed = datetime.fromisoformat(value)
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=LOCAL_TZ)
    except ValueError:
        return None


def resolve_daylight_end(
    sun: dict[str, Any],
    forecast_attributes: dict[str, Any],
    now: datetime,
) -> tuple[datetime, str]:
    """Return today's usable daylight endpoint and its evidence source.

    Recorder deliberately keeps only a small subset of ``sun.sun`` attributes
    on this HA version, so its latest row can be ``above_horizon`` without a
    ``next_setting`` value. Prefer the astronomical attribute when it survived;
    otherwise use the end of the final positive Solcast half-hour slot. This
    keeps the SELECT-only/no-HA-token isolation contract intact.
    """
    if sun.get("state") != "above_horizon":
        return now, "sun_below_horizon"

    raw_setting = sun.get("attributes", {}).get("next_setting")
    setting = parse_datetime(raw_setting)
    if setting is not None:
        setting = setting.astimezone(LOCAL_TZ)
        if setting > now:
            return setting, "recorder_next_setting"

    positive_slot_ends: list[datetime] = []
    for slot in forecast_attributes.get("detailedForecast", []):
        slot_start = parse_slot_start(slot)
        if slot_start is None or slot_start.astimezone(LOCAL_TZ).date() != now.date():
            continue
        try:
            estimates = tuple(
                float(slot.get(key) or 0.0)
                for key in ("pv_estimate10", "pv_estimate", "pv_estimate90")
            )
        except (TypeError, ValueError):
            continue
        if max(estimates) > 0:
            positive_slot_ends.append(slot_start + timedelta(hours=SOLAR_SLOT_HOURS))
    if positive_slot_ends:
        daylight_end = max(positive_slot_ends).astimezone(LOCAL_TZ)
        if daylight_end > now:
            return daylight_end, "solcast_last_positive_slot"

    raise ValueError("sun is above horizon but no future daylight endpoint is available")


def integrate_forecast(
    attributes: dict[str, Any],
    start: datetime,
    end: datetime,
) -> tuple[float, float, float, int]:
    totals = [0.0, 0.0, 0.0]
    used = 0
    for slot in attributes.get("detailedForecast", []):
        slot_start = parse_slot_start(slot)
        if slot_start is None:
            continue
        slot_end = slot_start + timedelta(hours=SOLAR_SLOT_HOURS)
        overlap_start = max(start, slot_start)
        overlap_end = min(end, slot_end)
        overlap_h = max((overlap_end - overlap_start).total_seconds() / 3600.0, 0.0)
        if overlap_h <= 0:
            continue
        try:
            totals[0] += max(float(slot.get("pv_estimate10", 0.0)), 0.0) * overlap_h
            totals[1] += max(float(slot.get("pv_estimate", 0.0)), 0.0) * overlap_h
            totals[2] += max(float(slot.get("pv_estimate90", 0.0)), 0.0) * overlap_h
            used += 1
        except (TypeError, ValueError):
            continue
    return totals[0], totals[1], totals[2], used


def historical_daily_calibration(cursor, now_date: date, days: int = 31):
    cursor.execute(
        """SELECT FROM_UNIXTIME(s.last_updated_ts), s.state
           FROM states s
           JOIN states_meta sm ON sm.metadata_id = s.metadata_id
           WHERE sm.entity_id = %s
             AND s.last_updated_ts >= UNIX_TIMESTAMP(NOW() - INTERVAL %s DAY)
             AND s.state NOT IN ('unknown', 'unavailable')
           ORDER BY s.last_updated_ts""",
        (SOLCAST_TOMORROW, days + 2),
    )
    forecasts: dict[date, float] = {}
    for timestamp, raw_state in cursor.fetchall():
        try:
            forecasts[timestamp.date() + timedelta(days=1)] = float(raw_state)
        except (TypeError, ValueError):
            continue

    cursor.execute(
        """SELECT DATE(FROM_UNIXTIME(s.last_updated_ts)), MAX(CAST(s.state AS DECIMAL(12,4)))
           FROM states s
           JOIN states_meta sm ON sm.metadata_id = s.metadata_id
           WHERE sm.entity_id = %s
             AND s.last_updated_ts >= UNIX_TIMESTAMP(NOW() - INTERVAL %s DAY)
             AND s.state NOT IN ('unknown', 'unavailable')
           GROUP BY DATE(FROM_UNIXTIME(s.last_updated_ts))""",
        (SOLAR_ACTUAL, days + 1),
    )
    actuals = {sample_date: float(value) for sample_date, value in cursor.fetchall() if value is not None}

    ratios: list[float] = []
    weights: list[float] = []
    dates: list[date] = []
    for target_date, forecast in sorted(forecasts.items()):
        if target_date >= now_date or forecast < 1.0 or target_date not in actuals:
            continue
        ratios.append(clamp(actuals[target_date] / forecast, 0.0, 2.0))
        weights.append(sample_weight(target_date, now_date))
        dates.append(target_date)
    return ratios, weights, dates


def archive_revision(
    cursor, now: datetime, target_date: date, latest_attrs: dict[str, Any]
) -> tuple[float | None, int]:
    try:
        cursor.execute(
            """SELECT snapshot_ts, slot_ts, p50_kw
               FROM brain4_solar_forecast_archive
               WHERE target_date = %s
                 AND snapshot_ts >= UTC_TIMESTAMP() - INTERVAL 12 HOUR
               ORDER BY snapshot_ts DESC, slot_ts""",
            (target_date,),
        )
        rows = cursor.fetchall()
    except Exception:
        return None, 0
    snapshots = sorted({row[0] for row in rows}, reverse=True)
    if len(snapshots) < 2:
        return None, len(snapshots)
    latest_snapshot = snapshots[0]
    eligible_baselines = [
        snapshot for snapshot in snapshots
        if snapshot <= latest_snapshot - timedelta(minutes=90)
    ]
    if not eligible_baselines:
        return None, len(snapshots)
    baseline_snapshot = eligible_baselines[0]
    baseline_rows = [row for row in rows if row[0] == baseline_snapshot]
    if not baseline_rows:
        return None, 0
    end = datetime.combine(now.date() + timedelta(days=1), time.min, LOCAL_TZ)
    latest_remaining = integrate_forecast(latest_attrs, now, end)[1]
    now_utc = now.astimezone(timezone.utc).replace(tzinfo=None)
    baseline_remaining = sum(
        float(p50_kw) * SOLAR_SLOT_HOURS
        for _snapshot, slot_ts, p50_kw in baseline_rows
        if slot_ts >= now_utc
    )
    if baseline_remaining < 0.25:
        return None, len(snapshots)
    return (latest_remaining / baseline_remaining - 1.0) * 100.0, len(snapshots)


def archive_health(cursor) -> dict[str, Any]:
    try:
        cursor.execute(
            """SELECT COUNT(*), COUNT(DISTINCT snapshot_ts), COUNT(DISTINCT target_date),
                      MAX(snapshot_ts), TIMESTAMPDIFF(MINUTE, MAX(snapshot_ts), UTC_TIMESTAMP())
               FROM brain4_solar_forecast_archive"""
        )
        rows, snapshots, target_days, newest, age = cursor.fetchone()
        return {
            "archive_rows": int(rows or 0),
            "archive_snapshots": int(snapshots or 0),
            "archive_target_days": int(target_days or 0),
            "archive_newest_utc": newest.isoformat() if newest else None,
            "archive_age_min": int(age) if age is not None else None,
        }
    except Exception:
        return {
            "archive_rows": 0,
            "archive_snapshots": 0,
            "archive_target_days": 0,
            "archive_newest_utc": None,
            "archive_age_min": None,
        }


def load_profiles(cursor, days: int = 210) -> dict[date, dict[int, float]]:
    cursor.execute(
        """SELECT DATE(FROM_UNIXTIME(st.start_ts)), HOUR(FROM_UNIXTIME(st.start_ts)), st.mean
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
    return profiles


def integrate_profile(
    profile: dict[int, float], fallback: dict[int, float], start_pos: float, hours: float
) -> tuple[float, float]:
    position = start_pos
    remaining = max(hours, 0.0)
    energy = 0.0
    observed = 0.0
    while remaining > 1e-9:
        absolute_hour = math.floor(position)
        hour = absolute_hour % 24
        step = min(1.0 - (position - absolute_hour), remaining)
        if hour in profile:
            power = profile[hour]
            observed += step
        else:
            power = fallback[hour]
        energy += power * step
        position += step
        remaining -= step
    return energy, observed / hours if hours > 0 else 1.0


def daylight_load_distribution(
    profiles: dict[date, dict[int, float]], now: datetime, hours: float
) -> tuple[float, float, int, float]:
    if hours <= 0:
        return 0.0, 0.0, 0, 0.0
    buckets: dict[int, list[float]] = defaultdict(list)
    for profile in profiles.values():
        for hour, value in profile.items():
            buckets[hour].append(value)
    fallback = {hour: statistics.median(values) for hour, values in buckets.items()}
    values: list[float] = []
    weights: list[float] = []
    start_pos = now.hour + now.minute / 60.0
    for sample_date, profile in sorted(profiles.items()):
        if sample_date >= now.date():
            continue
        energy, coverage = integrate_profile(profile, fallback, start_pos, hours)
        if coverage < 0.8:
            continue
        values.append(energy)
        weights.append(sample_weight(sample_date, now.date()))
    if not values:
        raise ValueError("no historical daylight load samples")
    return (
        weighted_quantile(values, weights, 0.5),
        weighted_quantile(values, weights, 0.9),
        len(values),
        effective_sample_size(weights),
    )


def calibrated_solar_quantiles(
    raw_p10: float,
    raw_p50: float,
    raw_p90: float,
    history_q10: float,
    history_q50: float,
    history_q90: float,
    capture_ratio: float | None,
    revision_pct: float | None,
) -> tuple[float, float, float, float, float]:
    capture_factor = 1.0
    if capture_ratio is not None:
        capture_factor = clamp(0.65 + 0.35 * capture_ratio, 0.70, 1.05)
    revision_factor = 1.0
    if revision_pct is not None and revision_pct < 0:
        revision_factor = clamp(1.0 + revision_pct / 200.0, 0.80, 1.0)
    p10 = min(raw_p10, raw_p50 * history_q10) * capture_factor * revision_factor
    p50 = raw_p50 * clamp(history_q50, 0.65, 1.10) * capture_factor * revision_factor
    p90 = raw_p90 * clamp(history_q90, 0.75, 1.20) * capture_factor
    p10 = max(p10, 0.0)
    p50 = max(p50, p10)
    p90 = max(p90, p50)
    return p10, p50, p90, capture_factor, revision_factor


def piecewise_quantile(p10: float, p50: float, p90: float, q: float) -> float:
    q = clamp(q, 0.0, 1.0)
    if q <= 0.1:
        return max(0.0, p10 * (0.75 + 2.5 * q))
    if q <= 0.5:
        return p10 + (p50 - p10) * (q - 0.1) / 0.4
    if q <= 0.9:
        return p50 + (p90 - p50) * (q - 0.5) / 0.4
    return p90 + (p90 - p50) * 0.5 * (q - 0.9) / 0.1


def project_battery_at_sunset(
    battery_kwh: float,
    capacity_kwh: float,
    solar_kwh: float,
    daylight_load_kwh: float,
    solar_charge_efficiency: float = 0.95,
) -> float:
    net = solar_kwh - daylight_load_kwh
    delta = net * solar_charge_efficiency if net >= 0 else net
    return clamp(battery_kwh + delta, 0.0, capacity_kwh)


def shortfall_probability(
    battery_kwh: float,
    capacity_kwh: float,
    floor_kwh: float,
    safety_kwh: float,
    solar: tuple[float, float, float],
    daylight: tuple[float, float, float],
    night: tuple[float, float, float],
) -> float:
    quantiles = [index / 20.0 for index in range(1, 20)]
    short = 0
    total = 0
    for solar_q in quantiles:
        solar_value = piecewise_quantile(*solar, solar_q)
        for daylight_q in quantiles:
            daylight_value = piecewise_quantile(*daylight, daylight_q)
            sunset_battery = project_battery_at_sunset(
                battery_kwh, capacity_kwh, solar_value, daylight_value
            )
            for night_q in quantiles:
                night_value = piecewise_quantile(*night, night_q)
                margin = sunset_battery - floor_kwh - safety_kwh - night_value
                short += int(margin < 0)
                total += 1
    return short / total if total else 0.0


def confidence_label(
    calibration_days: int,
    forecast_age_min: int | None,
    load_samples: int,
    archive_target_days: int,
) -> str:
    if forecast_age_min is None or forecast_age_min > 360 or load_samples < 20:
        return "low"
    if calibration_days >= 25 and archive_target_days >= 30:
        return "high"
    if calibration_days >= 14:
        return "medium"
    return "building"


def main() -> int:
    output: dict[str, Any] = {
        "method": "calibrated-p10-solar-plus-p90-load",
        "source": SOLCAST_TODAY,
        "load_source": LOAD_SENSOR,
        "shadow_only": True,
        "feeds_brain4_decisions": False,
    }
    try:
        connection = db_conn()
        cursor = connection.cursor()
        cursor.execute("SELECT NOW()")
        db_now = cursor.fetchone()[0]
        now = db_now.replace(tzinfo=LOCAL_TZ)

        entities = {
            entity: latest_record(cursor, entity)
            for entity in (
                SOLCAST_TODAY,
                SOLAR_ACTUAL,
                "sun.sun",
                "sensor.brain4_fast_soc_kwh",
                "input_number.brain4_battery_capacity_kwh",
                "number.fox_min_soc_on_grid",
                "sensor.brain4_load_distribution_shadow",
                "sensor.brain4_shadow_overnight_required_kwh",
                "sensor.brain4_overnight_required_kwh",
                "sensor.brain4_ranked_buy_window",
                "sensor.amber_general_price",
                "input_number.brain4_buy_limit",
                "input_number.brain4_round_trip_efficiency",
                "binary_sensor.ev_plugged_fused",
                WEATHER_ENTITY,
            )
        }
        solcast = entities[SOLCAST_TODAY]
        solcast_attributes, solcast_file_updated = load_solcast_file(now.date())
        if not solcast_attributes.get("detailedForecast"):
            raise ValueError("Solcast cache has no forecast slots for today")
        forecast_age_min = round((now - solcast_file_updated).total_seconds() / 60.0)

        sun = entities["sun.sun"] or {}
        daylight = sun.get("state") == "above_horizon"
        sunset, daylight_end_source = resolve_daylight_end(
            sun, solcast_attributes, now
        )
        daylight_hours = max((sunset - now).total_seconds() / 3600.0, 0.0)

        raw_solar = integrate_forecast(solcast_attributes, now, sunset)
        start_of_day = datetime.combine(now.date(), time.min, LOCAL_TZ)
        elapsed_forecast = integrate_forecast(solcast_attributes, start_of_day, now)
        actual_today = numeric(entities[SOLAR_ACTUAL], 0.0) or 0.0
        capture_ratio = (
            clamp(actual_today / elapsed_forecast[1], 0.0, 2.0)
            if elapsed_forecast[1] >= 2.0 and 8 <= now.hour <= 17
            else None
        )

        ratios, ratio_weights, ratio_dates = historical_daily_calibration(cursor, now.date())
        if len(ratios) < 7:
            history_q10 = history_q50 = history_q90 = 1.0
        else:
            history_q10 = weighted_quantile(ratios, ratio_weights, 0.10)
            history_q50 = weighted_quantile(ratios, ratio_weights, 0.50)
            history_q90 = weighted_quantile(ratios, ratio_weights, 0.90)
        revision_pct, revision_snapshots = archive_revision(
            cursor, now, now.date(), solcast_attributes
        )
        solar_p10, solar_p50, solar_p90, capture_factor, revision_factor = calibrated_solar_quantiles(
            raw_solar[0],
            raw_solar[1],
            raw_solar[2],
            history_q10,
            history_q50,
            history_q90,
            capture_ratio,
            revision_pct,
        )

        profiles = load_profiles(cursor)
        daylight_p50, daylight_p90, load_samples, load_effective = daylight_load_distribution(
            profiles, now, daylight_hours
        )
        daylight_p10 = max(daylight_p50 - (daylight_p90 - daylight_p50), 0.0)

        load_distribution = entities["sensor.brain4_load_distribution_shadow"] or {}
        load_attrs = load_distribution.get("attributes", {})
        night_p10 = float(load_attrs.get("window_p10_kwh"))
        night_p50 = float(load_attrs.get("window_p50_kwh"))
        night_p90 = float(load_attrs.get("window_p90_kwh"))
        load_samples = max(load_samples, int(load_attrs.get("sample_days", 0)))
        load_effective = max(load_effective, float(load_attrs.get("effective_sample_days", 0.0)))
        required_attrs = (entities["sensor.brain4_overnight_required_kwh"] or {}).get(
            "attributes", {}
        )
        safety_kwh = float(required_attrs.get("safety_buffer_kwh", 1.5))

        battery_kwh = numeric(entities["sensor.brain4_fast_soc_kwh"])
        capacity_kwh = numeric(entities["input_number.brain4_battery_capacity_kwh"], 40.0)
        floor_pct = numeric(entities["number.fox_min_soc_on_grid"], 10.0)
        if battery_kwh is None or capacity_kwh is None or floor_pct is None:
            raise ValueError("battery/floor input unavailable")
        floor_kwh = capacity_kwh * floor_pct / 100.0

        median_sunset = project_battery_at_sunset(
            battery_kwh, capacity_kwh, solar_p50, daylight_p50
        )
        conservative_sunset = project_battery_at_sunset(
            battery_kwh, capacity_kwh, solar_p10, daylight_p90
        )
        median_margin = median_sunset - floor_kwh - safety_kwh - night_p50
        conservative_margin = conservative_sunset - floor_kwh - safety_kwh - night_p90
        risk = shortfall_probability(
            battery_kwh,
            capacity_kwh,
            floor_kwh,
            safety_kwh,
            (solar_p10, solar_p50, solar_p90),
            (daylight_p10, daylight_p50, daylight_p90),
            (night_p10, night_p50, night_p90),
        )

        rte = numeric(entities["input_number.brain4_round_trip_efficiency"], 0.88) or 0.88
        stored_need = max(-conservative_margin, 0.0)
        battery_headroom = max(capacity_kwh - battery_kwh, 0.0)
        recommended_grid_kwh = min(stored_need / max(rte, 0.5), battery_headroom / max(rte, 0.5), 15.0)
        target_soc = clamp((battery_kwh + recommended_grid_kwh * rte) / capacity_kwh * 100.0, 0, 100)

        ranked = entities["sensor.brain4_ranked_buy_window"] or {}
        ranked_attrs = ranked.get("attributes", {})
        in_ranked_window = bool(ranked_attrs.get("in_buy_window", False))
        current_buy = numeric(entities["sensor.amber_general_price"])
        buy_limit = numeric(entities["input_number.brain4_buy_limit"], 0.20) or 0.20
        midday_window = daylight and time(9, 0) <= now.time() <= time(15, 30)
        if recommended_grid_kwh < 0.1:
            insurance_action = "not_needed"
        elif not midday_window:
            insurance_action = "outside_midday_window"
        elif current_buy is None or current_buy > buy_limit:
            insurance_action = "price_too_high"
        elif not in_ranked_window:
            insurance_action = "wait_for_ranked_buy"
        else:
            insurance_action = "buy_insurance_shadow"

        weather = entities[WEATHER_ENTITY] or {}
        weather_family = condition_family(str(weather.get("state", "")))
        archive = archive_health(cursor)
        cursor.close()
        connection.close()

        confidence = confidence_label(
            len(ratio_dates), forecast_age_min, load_samples, archive["archive_target_days"]
        )
        output.update(
            generated_at=now.isoformat(timespec="seconds"),
            daylight=daylight,
            daylight_hours=round(daylight_hours, 2),
            daylight_end_at=sunset.isoformat(timespec="seconds"),
            daylight_end_source=daylight_end_source,
            forecast_age_min=forecast_age_min,
            forecast_slots_used=raw_solar[3],
            raw_remaining_solar_p10_kwh=round(raw_solar[0], 3),
            raw_remaining_solar_p50_kwh=round(raw_solar[1], 3),
            raw_remaining_solar_p90_kwh=round(raw_solar[2], 3),
            calibrated_remaining_solar_p10_kwh=round(solar_p10, 3),
            calibrated_remaining_solar_p50_kwh=round(solar_p50, 3),
            calibrated_remaining_solar_p90_kwh=round(solar_p90, 3),
            actual_solar_today_kwh=round(actual_today, 3),
            forecast_elapsed_p50_kwh=round(elapsed_forecast[1], 3),
            capture_ratio=round(capture_ratio, 3) if capture_ratio is not None else None,
            capture_factor=round(capture_factor, 3),
            revision_3h_pct=round(revision_pct, 1) if revision_pct is not None else None,
            revision_factor=round(revision_factor, 3),
            revision_snapshots=revision_snapshots,
            historical_ratio_p10=round(history_q10, 3),
            historical_ratio_p50=round(history_q50, 3),
            historical_ratio_p90=round(history_q90, 3),
            calibration_days=len(ratio_dates),
            calibration_effective_days=round(effective_sample_size(ratio_weights), 1),
            weather_condition=weather.get("state"),
            weather_family=weather_family,
            weather_use="context-and-confidence-not-second-solcast-haircut",
            daylight_load_p50_kwh=round(daylight_p50, 3),
            daylight_load_p90_kwh=round(daylight_p90, 3),
            daylight_load_sample_days=load_samples,
            daylight_load_effective_days=round(load_effective, 1),
            night_load_p10_kwh=round(night_p10, 3),
            night_load_p50_kwh=round(night_p50, 3),
            night_load_p90_kwh=round(night_p90, 3),
            battery_kwh=round(battery_kwh, 3),
            battery_soc_pct=round(battery_kwh / capacity_kwh * 100.0, 1),
            battery_headroom_kwh=round(battery_headroom, 3),
            floor_kwh=round(floor_kwh, 3),
            safety_kwh=round(safety_kwh, 3),
            median_battery_at_sunset_kwh=round(median_sunset, 3),
            conservative_battery_at_sunset_kwh=round(conservative_sunset, 3),
            median_margin_at_dawn_kwh=round(median_margin, 3),
            conservative_margin_at_dawn_kwh=round(conservative_margin, 3),
            shortfall_probability_pct=round(risk * 100.0, 1),
            recommended_insurance_grid_kwh=round(recommended_grid_kwh, 2),
            insurance_target_soc_pct=round(target_soc, 1),
            insurance_action=insurance_action,
            midday_window=midday_window,
            current_buy_aud_per_kwh=current_buy,
            buy_limit_aud_per_kwh=buy_limit,
            in_ranked_buy_window=in_ranked_window,
            ranked_cheapest_aud_per_kwh=ranked_attrs.get("cheapest_price"),
            ev_plugged=(entities["binary_sensor.ev_plugged_fused"] or {}).get("state") == "on",
            ev_treatment="not-separately-reserved-whole-site-load-tail-retained",
            confidence=confidence,
            error=None,
            **archive,
        )
    except Exception as exc:
        output.update(error=f"{type(exc).__name__}: {exc}", shortfall_probability_pct=None)
    print(json.dumps(output, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
