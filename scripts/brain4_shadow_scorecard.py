#!/usr/bin/env python3
"""Unified observation-only scorecard for Brain4 shadows.

The scorecard turns the shadow estate into measurable evidence:

* component availability, age, confidence and archive depth;
* completed-window load-quantile coverage;
* completed 24-hour price-event Brier scores;
* time-weighted EV shadow/live divergence;
* ranked-engine and EV reserve-recovery health/maturity evidence;
* inverter mode starts, short segments and unaudited transitions;
* ledger freshness.

It emits JSON only. Every SQL statement is SELECT-only, it has no Home
Assistant token or service path, and no live decision consumes the result.
"""

from __future__ import annotations

import json
import math
import re
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from typing import Any


SECRETS = "/config/secrets.yaml"
LOCAL_TZ = timezone(timedelta(hours=10))
INVALID = {"unknown", "unavailable", "none", "None", ""}

LOAD_SHADOW = "sensor.brain4_load_distribution_shadow"
PROMOTED_LOAD = "sensor.brain4_shadow_overnight_load"
PRICE_SHADOW = "sensor.brain4_price_likelihood_shadow"
SOLAR_SHADOW = "sensor.brain4_solar_sufficiency_shadow"
INSURANCE_DECISION = "sensor.brain4_insurance_decision_shadow"
RANKED_SHADOW = "sensor.brain4_ranked_shadow"
EV_RECOVERY = "sensor.ev_reserve_recovery_shadow"
EV_SHADOW = "sensor.ev_shadow_target_amps"
EV_DIVERGENCE = "sensor.ev_shadow_divergence_a"
LEDGER = "sensor.brain4_ledger"
LEDGER_AGE = "sensor.brain4_ledger_age"
WORK_MODE = "select.fox_work_mode"
ACTION_AT = "input_datetime.brain4_last_action_at"
LOAD_SENSOR = "sensor.fox_load_power"
EV_POWER_SENSOR = "sensor.eva_teslamate_charger_power"
GARAGE_CEILING_LIGHT_POWER = "sensor.garage_ceilinglight_power"
BUY_SENSOR = "sensor.amber_general_price"
SELL_SENSOR = "sensor.amber_feed_in_price"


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


def parse_attrs(raw: Any) -> dict[str, Any]:
    if not raw:
        return {}
    if isinstance(raw, dict):
        return raw
    try:
        value = json.loads(raw)
        return value if isinstance(value, dict) else {}
    except (TypeError, ValueError):
        return {}


def as_float(value: Any, fallback: float | None = None) -> float | None:
    try:
        number = float(value)
        return number if math.isfinite(number) else fallback
    except (TypeError, ValueError):
        return fallback


def as_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


def latest_record(cursor, entity_id: str) -> dict[str, Any] | None:
    cursor.execute(
        """SELECT s.state, s.last_updated_ts, sa.shared_attrs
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
    return {"state": row[0], "ts": float(row[1]), "attrs": parse_attrs(row[2])}


def state_history(
    cursor, entity_id: str, since_ts: float, include_previous: bool = False
) -> list[tuple[float, str, dict[str, Any]]]:
    rows: list[tuple[float, str, dict[str, Any]]] = []
    if include_previous:
        cursor.execute(
            """SELECT s.last_updated_ts, s.state, sa.shared_attrs
               FROM states s
               JOIN states_meta sm ON sm.metadata_id = s.metadata_id
               LEFT JOIN state_attributes sa ON sa.attributes_id = s.attributes_id
               WHERE sm.entity_id = %s AND s.last_updated_ts < %s
               ORDER BY s.last_updated_ts DESC LIMIT 1""",
            (entity_id, since_ts),
        )
        prior = cursor.fetchone()
        if prior:
            rows.append((float(prior[0]), str(prior[1]), parse_attrs(prior[2])))
    cursor.execute(
        """SELECT s.last_updated_ts, s.state, sa.shared_attrs
           FROM states s
           JOIN states_meta sm ON sm.metadata_id = s.metadata_id
           LEFT JOIN state_attributes sa ON sa.attributes_id = s.attributes_id
           WHERE sm.entity_id = %s AND s.last_updated_ts >= %s
           ORDER BY s.last_updated_ts""",
        (entity_id, since_ts),
    )
    rows.extend(
        (float(ts), str(state), parse_attrs(attrs)) for ts, state, attrs in cursor.fetchall()
    )
    return rows


def component_health(record: dict[str, Any] | None, now_ts: float, max_age_min: float) -> dict[str, Any]:
    if record is None:
        return {"healthy": False, "state": "missing", "age_min": None, "error": "missing"}
    state = str(record["state"])
    attrs = record["attrs"]
    age = max((now_ts - record["ts"]) / 60.0, 0.0)
    error = attrs.get("error")
    healthy = state not in INVALID and not error and age <= max_age_min
    return {
        "healthy": healthy,
        "state": state,
        "age_min": round(age, 1),
        "confidence": attrs.get("confidence"),
        "error": error,
    }


def ranked_component_health(
    record: dict[str, Any] | None, now_ts: float, max_age_min: float = 3.0
) -> dict[str, Any]:
    health = component_health(record, now_ts, max_age_min)
    if record is None:
        return health
    attrs = record["attrs"]
    engine_status = str(attrs.get("status") or "missing")
    engine_reason = str(attrs.get("reason") or "missing")
    if health["healthy"] and engine_status != "ok":
        health["healthy"] = False
        health["error"] = f"engine_{engine_status}:{engine_reason}"
    health.update(
        engine_status=engine_status,
        engine_reason=engine_reason,
        forecast_age_s=as_float(attrs.get("forecast_age_s")),
    )
    return health


def recovery_component_health(
    record: dict[str, Any] | None, now_ts: float, max_age_min: float = 30.0
) -> dict[str, Any]:
    health = component_health(record, now_ts, max_age_min)
    if record is None:
        return health
    attrs = record["attrs"]
    isolation_ok = (
        as_bool(attrs.get("shadow_only"))
        and not as_bool(attrs.get("feeds_ev_control"))
        and not as_bool(attrs.get("feeds_brain4_decisions"))
        and attrs.get("actuation_path") == "none"
    )
    if health["healthy"] and not isolation_ok:
        health["healthy"] = False
        health["error"] = "isolation_contract_breach"
    health.update(
        policy_revision=attrs.get("policy_revision"),
        inputs_healthy=as_bool(attrs.get("inputs_healthy")),
        health_reasons=list(attrs.get("health_reasons") or []),
        blocking_reasons=list(attrs.get("blocking_reasons") or []),
        isolation_ok=isolation_ok,
    )
    return health


def ranked_daily_evidence(
    cursor, since_ts: float
) -> list[tuple[date, bool, bool, bool]]:
    """Aggregate the 60-second ranked stream in SQL before crossing into Python."""
    cursor.execute(
        """SELECT DATE(FROM_UNIXTIME(s.last_updated_ts)) AS local_day,
                  MAX(CASE WHEN JSON_UNQUOTE(
                        JSON_EXTRACT(sa.shared_attrs, '$.status')
                      ) = 'ok' THEN 1 ELSE 0 END) AS has_ok,
                  MAX(CASE WHEN JSON_UNQUOTE(
                        JSON_EXTRACT(sa.shared_attrs, '$.status')
                      ) = 'fail_closed' THEN 1 ELSE 0 END) AS has_fail_closed,
                  MAX(CASE WHEN JSON_UNQUOTE(
                        JSON_EXTRACT(sa.shared_attrs, '$.buy.eligible')
                      ) = 'true'
                      OR COALESCE(JSON_LENGTH(
                        JSON_EXTRACT(sa.shared_attrs, '$.buy.schedule')
                      ), 0) > 0
                      THEN 1 ELSE 0 END) AS has_eligible
           FROM states s
           JOIN states_meta sm ON sm.metadata_id = s.metadata_id
           LEFT JOIN state_attributes sa ON sa.attributes_id = s.attributes_id
           WHERE sm.entity_id = %s AND s.last_updated_ts >= %s
           GROUP BY local_day
           ORDER BY local_day""",
        (RANKED_SHADOW, since_ts),
    )
    return [
        (day, bool(has_ok), bool(has_fail_closed), bool(has_eligible))
        for day, has_ok, has_fail_closed, has_eligible in cursor.fetchall()
    ]


def recovery_daily_evidence(
    cursor, since_ts: float
) -> list[tuple[date, str, bool, bool, bool, bool, bool]]:
    """Project and aggregate recovery evidence without loading large attributes."""
    cursor.execute(
        """SELECT DATE(FROM_UNIXTIME(s.last_updated_ts)) AS local_day,
                  GROUP_CONCAT(DISTINCT NULLIF(JSON_UNQUOTE(
                    JSON_EXTRACT(sa.shared_attrs, '$.recovery_episode_id')
                  ), 'null')) AS episodes,
                  MAX(CASE WHEN COALESCE(CAST(JSON_UNQUOTE(
                        JSON_EXTRACT(sa.shared_attrs, '$.selected_interval_count')
                      ) AS DECIMAL(10,2)), 0) > 0
                      THEN 1 ELSE 0 END) AS has_plan,
                  MAX(CASE WHEN JSON_UNQUOTE(
                        JSON_EXTRACT(sa.shared_attrs, '$.policy_would_charge_now')
                      ) = 'true' THEN 1 ELSE 0 END) AS has_policy_opportunity,
                  MAX(CASE WHEN JSON_UNQUOTE(
                        JSON_EXTRACT(sa.shared_attrs, '$.would_charge_now')
                      ) = 'true' THEN 1 ELSE 0 END) AS has_strict_opportunity,
                  MAX(CASE WHEN JSON_CONTAINS(
                        JSON_EXTRACT(sa.shared_attrs, '$.blocking_reasons'),
                        JSON_QUOTE('source_coordination_not_ready')
                      ) = 1 THEN 1 ELSE 0 END) AS has_source_block,
                  MAX(CASE WHEN s.state = 'deadline_uncovered'
                      OR COALESCE(CAST(JSON_UNQUOTE(
                        JSON_EXTRACT(sa.shared_attrs, '$.uncovered_grid_kwh')
                      ) AS DECIMAL(10,3)), 0) > 0.05
                      THEN 1 ELSE 0 END) AS has_uncovered
           FROM states s
           JOIN states_meta sm ON sm.metadata_id = s.metadata_id
           LEFT JOIN state_attributes sa ON sa.attributes_id = s.attributes_id
           WHERE sm.entity_id = %s AND s.last_updated_ts >= %s
           GROUP BY local_day
           ORDER BY local_day""",
        (EV_RECOVERY, since_ts),
    )
    return [
        (
            day,
            str(episodes or ""),
            bool(has_plan),
            bool(has_policy_opportunity),
            bool(has_strict_opportunity),
            bool(has_source_block),
            bool(has_uncovered),
        )
        for (
            day,
            episodes,
            has_plan,
            has_policy_opportunity,
            has_strict_opportunity,
            has_source_block,
            has_uncovered,
        ) in cursor.fetchall()
    ]


def ranked_daily_summary(
    rows: list[tuple[date, bool, bool, bool]], today: date
) -> dict[str, Any]:
    completed = [
        (day, eligible)
        for day, has_ok, _has_fail_closed, eligible in rows
        if day < today and has_ok
    ]
    return {
        "ranked_observation_days": len({row[0] for row in rows}),
        "ranked_completed_days": len(completed),
        "ranked_eligible_days": sum(eligible for _day, eligible in completed),
        "ranked_zero_eligible_days": sum(not eligible for _day, eligible in completed),
        "ranked_fail_closed_days": len(
            {day for day, _has_ok, has_fail_closed, _eligible in rows if has_fail_closed}
        ),
    }


def recovery_daily_summary(
    rows: list[tuple[date, str, bool, bool, bool, bool, bool]]
) -> dict[str, Any]:
    episodes: set[str] = set()
    for _day, episode_csv, *_flags in rows:
        episodes.update(item for item in episode_csv.split(",") if item)
    return {
        "ev_recovery_observation_days": len({row[0] for row in rows}),
        "ev_recovery_episode_count": len(episodes),
        "ev_recovery_planned_days": sum(row[2] for row in rows),
        "ev_recovery_policy_opportunity_days": sum(row[3] for row in rows),
        "ev_recovery_strict_opportunity_days": sum(row[4] for row in rows),
        "ev_recovery_source_blocked_days": sum(row[5] for row in rows),
        "ev_recovery_uncovered_days": sum(row[6] for row in rows),
    }


def collapse_transitions(
    rows: list[tuple[float, str, dict[str, Any]]], since_ts: float
) -> list[tuple[float, str, str]]:
    transitions: list[tuple[float, str, str]] = []
    previous: str | None = None
    for ts, state, _attrs in rows:
        if previous is None:
            previous = state
            continue
        if state != previous:
            if ts >= since_ts:
                transitions.append((ts, previous, state))
            previous = state
    return transitions


# Task 509 (2026-11-18): foxess_modbus sometimes reports one 30 s poll of
# "Back-up" (or unknown/unavailable) 5-10 s after a write, then the real mode.
# Brain4 never writes Back-up and the battery keeps behaving as Self Use, so
# these single-poll readings are reporting artifacts, not mode transitions.
REPORTING_GLITCH_STATES = {"Back-up", *INVALID}
REPORTING_GLITCH_MAX_S = 45.0


def drop_reporting_glitches(
    rows: list[tuple[float, str, dict[str, Any]]],
) -> tuple[list[tuple[float, str, dict[str, Any]]], int]:
    kept: list[tuple[float, str, dict[str, Any]]] = []
    dropped = 0
    for index, row in enumerate(rows):
        ts, state, _attrs = row
        if (
            state in REPORTING_GLITCH_STATES
            and index + 1 < len(rows)
            and rows[index + 1][0] - ts <= REPORTING_GLITCH_MAX_S
        ):
            dropped += 1
            continue
        kept.append(row)
    return kept, dropped


def mode_metrics(cursor, now_ts: float, window_h: float = 24.0) -> dict[str, Any]:
    since = now_ts - window_h * 3600.0
    mode_rows = state_history(cursor, WORK_MODE, since, include_previous=True)
    mode_rows, glitches = drop_reporting_glitches(mode_rows)
    transitions = collapse_transitions(mode_rows, since)
    audit_rows = state_history(cursor, ACTION_AT, since - 10.0)
    audit_times = [ts for ts, state, _attrs in audit_rows if state not in INVALID]

    details: list[dict[str, Any]] = []
    unaudited = 0
    starts = 0
    short_segments = 0
    for index, (ts, previous, state) in enumerate(transitions):
        audited = any(abs(ts - audit_ts) <= 5.0 for audit_ts in audit_times)
        if not audited:
            unaudited += 1
        if state != "Self Use":
            starts += 1
        if index + 1 < len(transitions):
            duration_min = (transitions[index + 1][0] - ts) / 60.0
            if state != "Self Use" and duration_min < 5.0:
                short_segments += 1
        else:
            duration_min = (now_ts - ts) / 60.0
        details.append(
            {
                "at": datetime.fromtimestamp(ts, LOCAL_TZ).isoformat(timespec="seconds"),
                "from": previous,
                "to": state,
                "audited": audited,
                "duration_min": round(max(duration_min, 0.0), 1),
            }
        )
    return {
        "mode_window_hours": window_h,
        "mode_transitions": len(transitions),
        "mode_non_self_use_starts": starts,
        "mode_unaudited_transitions": unaudited,
        "mode_reporting_glitches": glitches,
        "mode_short_non_self_use_segments": short_segments,
        "mode_transition_details": details[-20:],
    }


def statistics_rows(cursor, entity_id: str, since_ts: float) -> list[tuple[float, float]]:
    cursor.execute(
        """SELECT st.start_ts, st.mean
           FROM statistics st
           JOIN statistics_meta sm ON sm.id = st.metadata_id
           WHERE sm.statistic_id = %s AND st.start_ts >= %s AND st.mean IS NOT NULL
           ORDER BY st.start_ts""",
        (entity_id, since_ts - 3600.0),
    )
    return [(float(ts), float(mean)) for ts, mean in cursor.fetchall()]


def integrate_statistics(
    rows: list[tuple[float, float]], start_ts: float, end_ts: float
) -> tuple[float, float]:
    energy = 0.0
    covered = 0.0
    for slot_start, mean_kw in rows:
        slot_end = slot_start + 3600.0
        overlap = max(min(end_ts, slot_end) - max(start_ts, slot_start), 0.0)
        if overlap > 0:
            energy += mean_kw * overlap / 3600.0
            covered += overlap
    required = max(end_ts - start_ts, 1.0)
    return energy, min(covered / required, 1.0)


def daily_representatives(
    rows: list[tuple[float, str, dict[str, Any]]], target_hour: float
) -> list[tuple[float, str, dict[str, Any]]]:
    grouped: dict[date, list[tuple[float, str, dict[str, Any]]]] = defaultdict(list)
    for row in rows:
        local = datetime.fromtimestamp(row[0], LOCAL_TZ)
        grouped[local.date()].append(row)
    selected = []
    for day_rows in grouped.values():
        selected.append(
            min(
                day_rows,
                key=lambda row: abs(
                    datetime.fromtimestamp(row[0], LOCAL_TZ).hour
                    + datetime.fromtimestamp(row[0], LOCAL_TZ).minute / 60.0
                    - target_hour
                ),
            )
        )
    return sorted(selected)


def load_calibration(cursor, now_ts: float) -> dict[str, Any]:
    history = state_history(cursor, LOAD_SHADOW, now_ts - 35 * 86400.0)
    predictions = daily_representatives(history, 17.0)
    if not predictions:
        return {"load_outcome_days": 0}
    stats = statistics_rows(cursor, LOAD_SENSOR, min(row[0] for row in predictions))
    outcomes: list[tuple[float, float, float, float]] = []
    for ts, _state, attrs in predictions:
        hours = as_float(attrs.get("window_hours"))
        p10 = as_float(attrs.get("window_p10_kwh"))
        p50 = as_float(attrs.get("window_p50_kwh"))
        p90 = as_float(attrs.get("window_p90_kwh"))
        offset = as_float(attrs.get("start_offset_h"), 0.0) or 0.0
        if None in (hours, p10, p50, p90) or hours is None or hours <= 0:
            continue
        start = ts + offset * 3600.0
        end = start + hours * 3600.0
        if end > now_ts - 3600.0:
            continue
        actual, coverage = integrate_statistics(stats, start, end)
        if coverage >= 0.80:
            outcomes.append((actual, p10, p50, p90))
    count = len(outcomes)
    if not count:
        return {"load_outcome_days": 0}
    return {
        "load_outcome_days": count,
        "load_p10_coverage_pct": round(100 * sum(a <= p10 for a, p10, _p50, _p90 in outcomes) / count, 1),
        "load_p50_coverage_pct": round(100 * sum(a <= p50 for a, _p10, p50, _p90 in outcomes) / count, 1),
        "load_p90_coverage_pct": round(100 * sum(a <= p90 for a, _p10, _p50, p90 in outcomes) / count, 1),
        "load_p50_mae_kwh": round(sum(abs(a - p50) for a, _p10, p50, _p90 in outcomes) / count, 3),
    }


def nearest_rank(values: list[float], percentile: float) -> float | None:
    """Return a deterministic nearest-rank percentile, or None for no data."""
    if not values:
        return None
    ordered = sorted(values)
    index = max(0, min(len(ordered) - 1, math.ceil(percentile * len(ordered)) - 1))
    return ordered[index]


def summarise_promoted_load_outcomes(
    outcomes: list[tuple[float, float]],
) -> dict[str, Any]:
    """Summarise saved promoted-model forecasts versus completed outcomes.

    Each tuple is (forecast_kwh, actual_house_only_kwh). The error convention is
    forecast minus actual, so a negative mean is systematic under-forecasting.
    """
    if not outcomes:
        return {"promoted_load_outcome_days": 0}
    errors = [forecast - actual for forecast, actual in outcomes]
    shortfalls = [actual - forecast for forecast, actual in outcomes]
    count = len(outcomes)
    return {
        "promoted_load_outcome_days": count,
        "promoted_load_mean_error_kwh": round(sum(errors) / count, 3),
        "promoted_load_mae_kwh": round(sum(abs(error) for error in errors) / count, 3),
        "promoted_load_rmse_kwh": round(
            math.sqrt(sum(error * error for error in errors) / count), 3
        ),
        "promoted_load_underforecast_days": sum(error < 0 for error in errors),
        "promoted_load_overforecast_days": sum(error > 0 for error in errors),
        "promoted_load_within_1kwh_pct": round(
            100 * sum(abs(error) <= 1.0 for error in errors) / count, 1
        ),
        "promoted_load_p90_shortfall_kwh": round(nearest_rank(shortfalls, 0.90) or 0.0, 3),
    }


def promoted_load_calibration(cursor, now_ts: float) -> dict[str, Any]:
    """Score the live-promoted load model over each saved exact night window.

    This is deliberately separate from ``load_calibration`` above: that metric
    scores the analytical whole-site distribution shadow. Here the forecast is
    the promoted median-hour-of-day model, and its outcome is native load less
    TeslaMate's measured charger power over the same saved horizon.
    """
    history = state_history(cursor, PROMOTED_LOAD, now_ts - 35 * 86400.0)
    predictions = daily_representatives(history, 17.0)
    candidates: list[tuple[float, float, float]] = []
    ev_decontaminated_days = 0
    for ts, state, attrs in predictions:
        forecast = as_float(state)
        hours = as_float(attrs.get("hours"))
        offset = as_float(attrs.get("start_offset_h"), 0.0) or 0.0
        if forecast is None or hours is None or hours <= 0:
            continue
        if not as_bool(attrs.get("ev_subtracted")):
            continue
        ev_decontaminated_days += 1
        start = ts + offset * 3600.0
        end = start + hours * 3600.0
        if end <= now_ts - 3600.0:
            candidates.append((forecast, start, end))

    if not candidates:
        return {
            "promoted_load_outcome_days": 0,
            "promoted_load_ev_decontaminated_days": ev_decontaminated_days,
        }

    first_start = min(start for _forecast, start, _end in candidates)
    native_load = statistics_rows(cursor, LOAD_SENSOR, first_start)
    ev_power = statistics_rows(cursor, EV_POWER_SENSOR, first_start)
    outcomes: list[tuple[float, float]] = []
    min_native_coverage = 1.0
    min_ev_power_coverage = 1.0
    for forecast, start, end in candidates:
        native_kwh, native_coverage = integrate_statistics(native_load, start, end)
        ev_kwh, ev_coverage = integrate_statistics(ev_power, start, end)
        min_native_coverage = min(min_native_coverage, native_coverage)
        min_ev_power_coverage = min(min_ev_power_coverage, ev_coverage)
        if native_coverage >= 0.80 and ev_coverage >= 0.80:
            # The native register contains the EV. The measured power stream,
            # not the forecast's conservative current-derived subtraction, is
            # the completed-outcome comparator.
            outcomes.append((forecast, max(native_kwh - ev_kwh, 0.0)))

    summary = summarise_promoted_load_outcomes(outcomes)
    summary.update(
        promoted_load_ev_decontaminated_days=ev_decontaminated_days,
        promoted_load_min_native_coverage_pct=round(100 * min_native_coverage, 1),
        promoted_load_min_ev_power_coverage_pct=round(100 * min_ev_power_coverage, 1),
    )
    return summary


def summarise_garage_ceiling_light_nights(nights: list[float]) -> dict[str, Any]:
    """Summarise overnight garage-ceiling-light energy in kWh.

    ``0.05 kWh`` is only an observation threshold: it avoids counting small
    rounding/noise rows as an active night and has no control meaning.
    """
    if not nights:
        return {"garage_ceiling_light_observation_days": 0}
    count = len(nights)
    return {
        "garage_ceiling_light_observation_days": count,
        "garage_ceiling_light_active_nights": sum(value >= 0.05 for value in nights),
        "garage_ceiling_light_high_energy_nights": sum(value >= 1.0 for value in nights),
        "garage_ceiling_light_total_kwh": round(sum(nights), 3),
        "garage_ceiling_light_mean_kwh": round(sum(nights) / count, 3),
        "garage_ceiling_light_max_kwh": round(max(nights), 3),
        "garage_ceiling_light_latest_kwh": round(nights[-1], 3),
    }


def garage_ceiling_light_observation(cursor, now_ts: float) -> dict[str, Any]:
    """Measure the garage ceiling light over completed saved overnight windows.

    The light is observation-only. It uses saved model windows solely to give a
    stable, decision-relevant sunset-to-dawn comparison interval; it is not an
    input to the model and does not require the EV decontamination gate.
    """
    history = state_history(cursor, PROMOTED_LOAD, now_ts - 35 * 86400.0)
    predictions = daily_representatives(history, 17.0)
    windows: list[tuple[float, float]] = []
    for ts, _state, attrs in predictions:
        hours = as_float(attrs.get("hours"))
        offset = as_float(attrs.get("start_offset_h"), 0.0) or 0.0
        if hours is None or hours <= 0:
            continue
        start = ts + offset * 3600.0
        end = start + hours * 3600.0
        if end <= now_ts - 3600.0:
            windows.append((start, end))
    if not windows:
        return {"garage_ceiling_light_observation_days": 0}

    power_rows = statistics_rows(
        cursor, GARAGE_CEILING_LIGHT_POWER, min(start for start, _end in windows)
    )
    nights: list[float] = []
    min_coverage = 1.0
    for start, end in windows:
        watt_hours, coverage = integrate_statistics(power_rows, start, end)
        min_coverage = min(min_coverage, coverage)
        if coverage >= 0.80:
            nights.append(watt_hours / 1000.0)

    summary = summarise_garage_ceiling_light_nights(nights)
    summary["garage_ceiling_light_min_coverage_pct"] = round(100 * min_coverage, 1)
    return summary


def numeric_state_history(cursor, entity_id: str, since_ts: float) -> list[tuple[float, float]]:
    rows = state_history(cursor, entity_id, since_ts, include_previous=True)
    result = []
    for ts, state, _attrs in rows:
        value = as_float(state)
        if value is not None:
            result.append((ts, value))
    return result


def price_calibration(cursor, now_ts: float) -> dict[str, Any]:
    history = state_history(cursor, PRICE_SHADOW, now_ts - 35 * 86400.0)
    predictions = daily_representatives(history, 12.0)
    completed = [row for row in predictions if row[0] + 24 * 3600 <= now_ts]
    if not completed:
        return {"price_outcome_days": 0}
    since = min(row[0] for row in completed)
    buys = numeric_state_history(cursor, BUY_SENSOR, since)
    sells = numeric_state_history(cursor, SELL_SENSOR, since)
    buy_scores: list[float] = []
    sell_scores: list[float] = []
    buy_hits = 0
    sell_hits = 0
    for ts, _state, attrs in completed:
        buy_p = as_float(attrs.get("buy_below_10c_probability_pct"))
        sell_p = as_float(attrs.get("profitable_sell_probability_pct"))
        threshold = as_float(attrs.get("profitable_sell_threshold_aud_per_kwh"))
        if None in (buy_p, sell_p, threshold):
            continue
        end = ts + 24 * 3600.0
        buy_hit = any(ts <= sample_ts <= end and value <= 0.10 for sample_ts, value in buys)
        sell_hit = any(ts <= sample_ts <= end and value >= threshold for sample_ts, value in sells)
        buy_hits += int(buy_hit)
        sell_hits += int(sell_hit)
        buy_scores.append((buy_p / 100.0 - int(buy_hit)) ** 2)
        sell_scores.append((sell_p / 100.0 - int(sell_hit)) ** 2)
    count = len(buy_scores)
    if not count:
        return {"price_outcome_days": 0}
    return {
        "price_outcome_days": count,
        "price_buy_brier": round(sum(buy_scores) / count, 4),
        "price_sell_brier": round(sum(sell_scores) / count, 4),
        "price_buy_event_rate_pct": round(100 * buy_hits / count, 1),
        "price_sell_event_rate_pct": round(100 * sell_hits / count, 1),
    }


def ev_divergence(cursor, now_ts: float, window_h: float = 24.0) -> dict[str, Any]:
    since = now_ts - window_h * 3600.0
    rows = state_history(cursor, EV_DIVERGENCE, since, include_previous=True)
    clean: list[tuple[float, float]] = []
    for ts, state, _attrs in rows:
        value = as_float(state)
        if value is not None:
            clean.append((ts, value))
    if not clean:
        return {"ev_observed_hours": 0.0}
    total_s = 0.0
    abs_amp_s = 0.0
    divergent_s = 0.0
    opportunity_s = 0.0
    max_abs = 0.0
    for index, (ts, value) in enumerate(clean):
        start = max(ts, since)
        end = min(clean[index + 1][0] if index + 1 < len(clean) else now_ts, now_ts)
        duration = max(end - start, 0.0)
        total_s += duration
        abs_amp_s += abs(value) * duration
        divergent_s += duration if abs(value) >= 1.0 else 0.0
        opportunity_s += duration if value > 0 else 0.0
        max_abs = max(max_abs, abs(value))
    return {
        "ev_observed_hours": round(total_s / 3600.0, 1),
        "ev_mean_abs_divergence_a": round(abs_amp_s / total_s, 2) if total_s else None,
        "ev_max_abs_divergence_a": round(max_abs, 1),
        "ev_divergent_minutes": round(divergent_s / 60.0, 1),
        "ev_shadow_more_current_minutes": round(opportunity_s / 60.0, 1),
    }


def main() -> int:
    output: dict[str, Any] = {
        "method": "recorder-calibration-and-control-audit",
        "shadow_only": True,
        "feeds_brain4_decisions": False,
    }
    try:
        connection = db_conn()
        cursor = connection.cursor()
        cursor.execute("SELECT UNIX_TIMESTAMP(NOW()), NOW()")
        now_ts, db_now = cursor.fetchone()
        now_ts = float(now_ts)

        records = {
            "load": latest_record(cursor, LOAD_SHADOW),
            "price": latest_record(cursor, PRICE_SHADOW),
            "solar": latest_record(cursor, SOLAR_SHADOW),
            "insurance_decision": latest_record(cursor, INSURANCE_DECISION),
            "ranked": latest_record(cursor, RANKED_SHADOW),
            "ev_recovery": latest_record(cursor, EV_RECOVERY),
            "ev": latest_record(cursor, EV_SHADOW),
            "ledger": latest_record(cursor, LEDGER),
            "ledger_age": latest_record(cursor, LEDGER_AGE),
        }
        components = {
            "load": component_health(records["load"], now_ts, 30),
            "price": component_health(records["price"], now_ts, 30),
            "solar": component_health(records["solar"], now_ts, 30),
            "insurance_decision": component_health(records["insurance_decision"], now_ts, 30),
            "ranked": ranked_component_health(records["ranked"], now_ts),
            "ev_recovery": recovery_component_health(records["ev_recovery"], now_ts),
            "ev": component_health(records["ev"], now_ts, 20),
            "ledger": component_health(records["ledger"], now_ts, 20),
        }
        unhealthy = [name for name, health in components.items() if not health["healthy"]]

        ledger_age = as_float((records["ledger_age"] or {}).get("state"))
        ledger_attrs = (records["ledger"] or {}).get("attrs", {})
        solar_attrs = (records["solar"] or {}).get("attrs", {})
        price_attrs = (records["price"] or {}).get("attrs", {})
        ranked_attrs = (records["ranked"] or {}).get("attrs", {})
        recovery_attrs = (records["ev_recovery"] or {}).get("attrs", {})
        ranked_buy = ranked_attrs.get("buy") or {}
        ranked_sell = ranked_attrs.get("sell") or {}

        mode = mode_metrics(cursor, now_ts)
        load = load_calibration(cursor, now_ts)
        promoted_load = promoted_load_calibration(cursor, now_ts)
        garage_ceiling_light = garage_ceiling_light_observation(cursor, now_ts)
        price = price_calibration(cursor, now_ts)
        ev = ev_divergence(cursor, now_ts)
        ranked_evidence = ranked_daily_summary(
            ranked_daily_evidence(cursor, now_ts - 35 * 86400.0),
            datetime.fromtimestamp(now_ts, LOCAL_TZ).date(),
        )
        recovery_evidence = recovery_daily_summary(
            recovery_daily_evidence(cursor, now_ts - 35 * 86400.0)
        )

        maturity_blockers: list[str] = []
        if load.get("load_outcome_days", 0) < 7:
            maturity_blockers.append("load_outcomes_lt_7")
        if price.get("price_outcome_days", 0) < 7:
            maturity_blockers.append("price_outcomes_lt_7")
        if int(solar_attrs.get("archive_target_days") or 0) < 14:
            maturity_blockers.append("solar_archive_target_days_lt_14")
        if int(price_attrs.get("calibration_days") or 0) < 14:
            maturity_blockers.append("price_calibration_days_lt_14")
        if ranked_evidence["ranked_completed_days"] < 3:
            maturity_blockers.append("ranked_completed_days_lt_3")
        if ranked_evidence["ranked_eligible_days"] < 1:
            maturity_blockers.append("ranked_eligible_days_lt_1")
        if ranked_evidence["ranked_zero_eligible_days"] < 1:
            maturity_blockers.append("ranked_zero_eligible_days_lt_1")
        if recovery_evidence["ev_recovery_observation_days"] < 7:
            maturity_blockers.append("ev_recovery_observation_days_lt_7")
        if recovery_evidence["ev_recovery_episode_count"] < 1:
            maturity_blockers.append("ev_recovery_natural_episodes_lt_1")
        if recovery_attrs.get("deadline_source") == "default_06:00":
            maturity_blockers.append("ev_recovery_departure_contract_missing")
        if not as_bool(recovery_attrs.get("source_coordination_ready")):
            maturity_blockers.append("ev_recovery_source_coordination_not_ready")

        attention: list[str] = []
        if unhealthy:
            attention.append("unhealthy_components:" + ",".join(unhealthy))
        if ledger_age is None or ledger_age > 20:
            attention.append("ledger_stale")
        if mode["mode_unaudited_transitions"]:
            attention.append("unaudited_mode_transitions")
        if records["ev_recovery"] and not as_bool(recovery_attrs.get("inputs_healthy")):
            attention.append("ev_recovery_inputs_unhealthy")
        if records["ev_recovery"] and recovery_attrs.get("policy_revision") != "ev-recovery-v1":
            attention.append("ev_recovery_policy_revision_mismatch")
        if (
            not as_bool(recovery_attrs.get("source_coordination_ready"))
            and (
                as_bool(recovery_attrs.get("would_charge_now"))
                or (as_float(recovery_attrs.get("would_command_amps"), 0.0) or 0.0) > 0
            )
        ):
            attention.append("ev_recovery_strict_output_nonzero_without_source")
        if load.get("load_outcome_days", 0) >= 7:
            p90_coverage = float(load.get("load_p90_coverage_pct", 0))
            if not 75 <= p90_coverage <= 100:
                attention.append("load_p90_miscalibrated")
        if price.get("price_outcome_days", 0) >= 7 and max(
            float(price.get("price_buy_brier", 0)), float(price.get("price_sell_brier", 0))
        ) > 0.25:
            attention.append("price_brier_high")

        if unhealthy or ledger_age is None or ledger_age > 20:
            status = "degraded"
        elif attention:
            status = "attention"
        elif maturity_blockers:
            status = "building"
        else:
            status = "observing"

        output.update(
            generated_at=db_now.replace(tzinfo=LOCAL_TZ).isoformat(timespec="seconds"),
            status=status,
            component_health=components,
            healthy_components=len(components) - len(unhealthy),
            component_count=len(components),
            unhealthy_components=unhealthy,
            ledger_age_min=round(ledger_age, 1) if ledger_age is not None else None,
            ledger_tranche_count=int(ledger_attrs.get("tranche_count") or 0),
            solar_calibration_days=int(solar_attrs.get("calibration_days") or 0),
            solar_archive_snapshots=int(solar_attrs.get("archive_snapshots") or 0),
            solar_archive_target_days=int(solar_attrs.get("archive_target_days") or 0),
            solar_shortfall_probability_pct=as_float(solar_attrs.get("shortfall_probability_pct")),
            solar_recommended_insurance_kwh=as_float(solar_attrs.get("recommended_insurance_grid_kwh")),
            price_calibration_days=int(price_attrs.get("calibration_days") or 0),
            ranked_status=ranked_attrs.get("status"),
            ranked_reason=ranked_attrs.get("reason"),
            ranked_forecast_age_s=as_float(ranked_attrs.get("forecast_age_s")),
            ranked_buy_in_window=as_bool(ranked_buy.get("in_window")),
            ranked_sell_in_window=as_bool(ranked_sell.get("in_window")),
            ranked_buy_budget_min=as_float(ranked_buy.get("budget_min")),
            ranked_buy_spent_min=as_float(ranked_buy.get("spent_min")),
            ranked_buy_remaining_min=as_float(ranked_buy.get("remaining_min")),
            ranked_buy_schedule_count=len(ranked_buy.get("schedule") or []),
            ranked_sell_schedule_count=len(ranked_sell.get("schedule") or []),
            ranked_sell_advisory_only=as_bool(ranked_sell.get("advisory_only")),
            ev_recovery_status=recovery_attrs.get("status"),
            ev_recovery_policy_revision=recovery_attrs.get("policy_revision"),
            ev_recovery_inputs_healthy=as_bool(recovery_attrs.get("inputs_healthy")),
            ev_recovery_health_reasons=list(recovery_attrs.get("health_reasons") or []),
            ev_recovery_blocking_reasons=list(recovery_attrs.get("blocking_reasons") or []),
            ev_recovery_current_soc_pct=as_float(recovery_attrs.get("current_soc_pct")),
            ev_recovery_latched=as_bool(recovery_attrs.get("recovery_latched")),
            ev_recovery_emergency_latched=as_bool(recovery_attrs.get("emergency_latched")),
            ev_recovery_target_soc_pct=as_float(recovery_attrs.get("recovery_target_soc")),
            ev_recovery_grid_kwh=as_float(recovery_attrs.get("recovery_grid_kwh")),
            ev_recovery_deadline_source=recovery_attrs.get("deadline_source"),
            ev_recovery_deadline_at=recovery_attrs.get("deadline_at"),
            ev_recovery_forecast_complete=as_bool(
                recovery_attrs.get("forecast_complete_to_deadline")
            ),
            ev_recovery_selected_interval_count=int(
                as_float(recovery_attrs.get("selected_interval_count"), 0.0) or 0
            ),
            ev_recovery_planned_grid_kwh=as_float(recovery_attrs.get("planned_grid_kwh")),
            ev_recovery_uncovered_grid_kwh=as_float(recovery_attrs.get("uncovered_grid_kwh")),
            ev_recovery_source_coordination_ready=as_bool(
                recovery_attrs.get("source_coordination_ready")
            ),
            ev_recovery_policy_would_charge_now=as_bool(
                recovery_attrs.get("policy_would_charge_now")
            ),
            ev_recovery_would_charge_now=as_bool(recovery_attrs.get("would_charge_now")),
            ev_recovery_policy_would_command_amps=int(
                as_float(recovery_attrs.get("policy_would_command_amps"), 0.0) or 0
            ),
            ev_recovery_would_command_amps=int(
                as_float(recovery_attrs.get("would_command_amps"), 0.0) or 0
            ),
            maturity_blockers=maturity_blockers,
            attention_reasons=attention,
            error=None,
            **mode,
            **load,
            **promoted_load,
            **garage_ceiling_light,
            **price,
            **ev,
            **ranked_evidence,
            **recovery_evidence,
        )
        cursor.close()
        connection.close()
    except Exception as exc:
        output.update(status="degraded", error=f"{type(exc).__name__}: {exc}")
    print(json.dumps(output, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
