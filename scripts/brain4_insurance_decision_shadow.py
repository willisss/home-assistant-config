#!/usr/bin/env python3
"""Persistent, exact-ranked insurance decision input for Brain4.

This engine turns the solar-sufficiency recommendation into an explicit,
counterfactual charge plan: whether it would charge now, the grid kWh and
battery kWh involved, the target SoC, and the ranked half-hour slots it would
use.  Its latch is restored from Recorder and uses two-scan entry/release
persistence with risk hysteresis.

Every SQL statement is SELECT-only.  The process has no Home Assistant token,
service call, automation, inverter path, EV path, or helper write.  Its sensor
is consumed only by the separately armed, fail-closed insurance canary request.
"""

from __future__ import annotations

import json
import math
import re
from datetime import datetime, time, timedelta, timezone
from typing import Any


SECRETS = "/config/secrets.yaml"
LOCAL_TZ = timezone(timedelta(hours=10))

SOURCE = "sensor.brain4_solar_sufficiency_shadow"
RANKED = "sensor.brain4_ranked_shadow"
SELF = "sensor.brain4_insurance_decision_shadow"
BATTERY = "sensor.brain4_fast_soc_kwh"
CAPACITY = "input_number.brain4_battery_capacity_kwh"
EFFICIENCY = "input_number.brain4_round_trip_efficiency"
BUY_LIMIT = "input_number.brain4_buy_limit"
CHARGE_POWER = "number.fox_force_charge_power"

ENTER_RISK_PCT = 40.0
RELEASE_RISK_PCT = 20.0
ENTER_MIN_KWH = 1.0
RELEASE_MAX_KWH = 0.5
PERSISTENCE_SCANS = 2
MAX_SOURCE_AGE_MIN = 30.0
MAX_RANKED_AGE_MIN = 3.0
MAX_BATTERY_AGE_MIN = 15.0
MAX_PLAN_GRID_KWH = 15.0
MIN_TARGET_GAP_PCT = 0.5
DEFAULT_CHARGE_POWER_KW = 9.9
INVALID = {"", "unknown", "unavailable", "none", "None"}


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


def restore_latch(prior_attrs: dict[str, Any], decision_date: str) -> bool:
    """Restore persistence only inside the same Brisbane insurance day."""
    return as_bool(prior_attrs.get("latched")) and prior_attrs.get("decision_date") == decision_date


def parse_datetime(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        parsed = datetime.fromisoformat(value)
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=LOCAL_TZ)
    except ValueError:
        return None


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
    return {"state": str(row[0]), "ts": float(row[1]), "attrs": parse_attrs(row[2])}


def recent_records(cursor, entity_id: str, limit: int = 8) -> list[dict[str, Any]]:
    cursor.execute(
        """SELECT s.state, s.last_updated_ts, sa.shared_attrs
           FROM states s
           JOIN states_meta sm ON sm.metadata_id = s.metadata_id
           LEFT JOIN state_attributes sa ON sa.attributes_id = s.attributes_id
           WHERE sm.entity_id = %s
           ORDER BY s.last_updated_ts DESC LIMIT %s""",
        (entity_id, limit),
    )
    return [
        {"state": str(state), "ts": float(ts), "attrs": parse_attrs(attrs)}
        for state, ts, attrs in cursor.fetchall()
    ]


def record_age_min(record: dict[str, Any] | None, now_ts: float) -> float | None:
    if not record:
        return None
    return max((now_ts - float(record["ts"])) / 60.0, 0.0)


def source_values(record: dict[str, Any]) -> dict[str, Any]:
    attrs = record.get("attrs", {})
    return {
        "risk_pct": as_float(attrs.get("shortfall_probability_pct"), as_float(record.get("state"))),
        "recommended_grid_kwh": as_float(attrs.get("recommended_insurance_grid_kwh")),
        "target_soc_pct": as_float(attrs.get("insurance_target_soc_pct")),
        "source_battery_kwh": as_float(attrs.get("battery_kwh")),
        "source_battery_soc_pct": as_float(attrs.get("battery_soc_pct")),
        "confidence": str(attrs.get("confidence") or "unknown").lower(),
        "error": attrs.get("error"),
        "daylight": as_bool(attrs.get("daylight")),
        "daylight_end_at": attrs.get("daylight_end_at"),
    }


def source_health(record: dict[str, Any] | None, now_ts: float) -> tuple[bool, list[str]]:
    reasons: list[str] = []
    if not record:
        return False, ["source_missing"]
    values = source_values(record)
    age = record_age_min(record, now_ts)
    if record.get("state") in INVALID:
        reasons.append("source_state_invalid")
    if age is None or age > MAX_SOURCE_AGE_MIN:
        reasons.append("source_stale")
    if values["error"]:
        reasons.append("source_error")
    for key in ("risk_pct", "recommended_grid_kwh", "target_soc_pct"):
        if values[key] is None:
            reasons.append(f"source_{key}_missing")
    if values["confidence"] not in {"medium", "high"}:
        reasons.append("source_confidence_below_medium")
    return not reasons, reasons


def source_flags(record: dict[str, Any], now_ts: float) -> tuple[bool, bool, bool]:
    healthy, _reasons = source_health(record, now_ts)
    if not healthy:
        return False, False, False
    values = source_values(record)
    risk = float(values["risk_pct"])
    recommendation = float(values["recommended_grid_kwh"])
    target = float(values["target_soc_pct"])
    current_soc = values["source_battery_soc_pct"]
    target_reached = current_soc is not None and target <= float(current_soc) + MIN_TARGET_GAP_PCT
    entry = (
        risk >= ENTER_RISK_PCT
        and recommendation >= ENTER_MIN_KWH
        and not target_reached
        and values["daylight"]
    )
    release = risk <= RELEASE_RISK_PCT or recommendation <= RELEASE_MAX_KWH or target_reached
    return entry, release, target_reached


def consecutive_counts(records: list[dict[str, Any]], now_ts: float) -> tuple[int, int]:
    entry_count = 0
    release_count = 0
    for record in records:
        entry, _release, _target = source_flags(record, now_ts)
        if entry:
            entry_count += 1
        else:
            break
    for record in records:
        _entry, release, _target = source_flags(record, now_ts)
        if release:
            release_count += 1
        else:
            break
    return entry_count, release_count


def latch_decision(
    previous_latched: bool,
    entry_count: int,
    release_count: int,
    inputs_healthy: bool,
) -> tuple[bool, str]:
    """Apply two-sided persistence without turning bad data into a decision."""
    if not inputs_healthy:
        return previous_latched, "invalid_hold" if previous_latched else "invalid"
    if previous_latched:
        if release_count >= PERSISTENCE_SCANS:
            return False, "released"
        return True, "release_pending" if release_count else "held"
    if entry_count >= PERSISTENCE_SCANS:
        return True, "entered"
    return False, "arming" if entry_count else "monitoring"


def bounded_proposal(
    recommended_grid_kwh: float,
    target_soc_pct: float,
    battery_kwh: float,
    capacity_kwh: float,
    efficiency: float,
) -> dict[str, float]:
    efficiency = min(max(efficiency, 0.5), 1.0)
    capacity_kwh = max(capacity_kwh, 0.1)
    target_stored_kwh = min(max(target_soc_pct, 0.0), 100.0) / 100.0 * capacity_kwh
    target_grid_need = max(target_stored_kwh - battery_kwh, 0.0) / efficiency
    grid_kwh = min(max(recommended_grid_kwh, 0.0), target_grid_need, MAX_PLAN_GRID_KWH)
    battery_gain = grid_kwh * efficiency
    achieved_soc = min((battery_kwh + battery_gain) / capacity_kwh * 100.0, 100.0)
    return {
        "grid_kwh": grid_kwh,
        "battery_gain_kwh": battery_gain,
        "target_soc_pct": achieved_soc,
        "target_grid_need_kwh": target_grid_need,
    }


def normalize_charge_power_kw(record: dict[str, Any] | None) -> float:
    value = as_float((record or {}).get("state"), DEFAULT_CHARGE_POWER_KW)
    if value is None or value <= 0:
        return DEFAULT_CHARGE_POWER_KW
    unit = str((record or {}).get("attrs", {}).get("unit_of_measurement") or "").lower()
    if unit in {"w", "watt", "watts"} or value > 100:
        value /= 1000.0
    return min(max(value, 0.1), 20.0)


def insurance_window(source: dict[str, Any], now: datetime) -> tuple[datetime, datetime]:
    daylight_end = parse_datetime(source.get("daylight_end_at"))
    window_start = datetime.combine(now.date(), time(9, 0), LOCAL_TZ)
    fixed_end = datetime.combine(now.date(), time(16, 0), LOCAL_TZ)
    window_end = min(daylight_end.astimezone(LOCAL_TZ), fixed_end) if daylight_end else fixed_end
    return window_start, window_end


def normalize_ranked_slots(raw_slots: Any) -> list[dict[str, Any]]:
    if isinstance(raw_slots, str):
        try:
            raw_slots = json.loads(raw_slots)
        except (TypeError, ValueError):
            return []
    if not isinstance(raw_slots, list):
        return []
    slots: list[dict[str, Any]] = []
    for item in raw_slots:
        if not isinstance(item, dict):
            continue
        start = parse_datetime(item.get("start_time") or item.get("time") or item.get("t"))
        end = parse_datetime(item.get("end_time"))
        duration_min = as_float(item.get("duration_min"), 30.0) or 30.0
        price = as_float(item.get("price"), as_float(item.get("p")))
        if start is None or price is None:
            continue
        start = start.astimezone(LOCAL_TZ)
        end = end.astimezone(LOCAL_TZ) if end is not None else start + timedelta(minutes=duration_min)
        if end <= start:
            continue
        slots.append({"start": start, "end": end, "price": price})
    return slots


def select_ranked_slots(
    raw_slots: Any,
    now: datetime,
    requested_grid_kwh: float,
    charge_power_kw: float,
    buy_limit: float,
    window_start: datetime,
    window_end: datetime,
) -> dict[str, Any]:
    """Choose the cheapest eligible slots, then expose them chronologically."""
    candidates: list[dict[str, Any]] = []
    for slot in normalize_ranked_slots(raw_slots):
        start = slot["start"]
        end = slot["end"]
        effective_start = max(start, now, window_start)
        effective_end = min(end, window_end)
        available_minutes = max((effective_end - effective_start).total_seconds() / 60.0, 0.0)
        if available_minutes <= 0 or slot["price"] > buy_limit:
            continue
        candidates.append(
            {
                **slot,
                "effective_start": effective_start,
                "effective_end": effective_end,
                "available_minutes": available_minutes,
                "available_kwh": charge_power_kw * available_minutes / 60.0,
            }
        )

    ranked = sorted(candidates, key=lambda slot: (slot["price"], slot["start"]))
    remaining = max(requested_grid_kwh, 0.0)
    selected: list[dict[str, Any]] = []
    estimated_cost = 0.0
    for price_rank, slot in enumerate(ranked, start=1):
        if remaining <= 1e-9:
            break
        planned_kwh = min(slot["available_kwh"], remaining)
        planned_minutes = planned_kwh / charge_power_kw * 60.0
        planned_end = slot["effective_start"] + timedelta(minutes=planned_minutes)
        selected.append(
            {
                "start": slot["start"].isoformat(timespec="minutes"),
                "end": slot["end"].isoformat(timespec="minutes"),
                "planned_start": slot["effective_start"].isoformat(timespec="seconds"),
                "planned_end": planned_end.isoformat(timespec="seconds"),
                "price_aud_per_kwh": round(slot["price"], 4),
                "price_rank": price_rank,
                "available_minutes": round(slot["available_minutes"], 1),
                "planned_minutes": round(planned_minutes, 1),
                "planned_grid_kwh": round(planned_kwh, 3),
            }
        )
        estimated_cost += planned_kwh * slot["price"]
        remaining -= planned_kwh

    selected.sort(key=lambda slot: slot["planned_start"])
    planned = max(requested_grid_kwh - max(remaining, 0.0), 0.0)
    available = sum(slot["available_kwh"] for slot in candidates)
    would_charge_now = any(
        parse_datetime(slot["planned_start"]) <= now < parse_datetime(slot["planned_end"])
        for slot in selected
    )
    upcoming = [slot for slot in selected if parse_datetime(slot["planned_end"]) > now]
    return {
        "candidate_count": len(candidates),
        "selected_slots": selected,
        "selected_slot_count": len(selected),
        "available_ranked_capacity_kwh": available,
        "planned_grid_kwh": planned,
        "uncovered_grid_kwh": max(remaining, 0.0),
        "estimated_cost_aud": estimated_cost,
        "would_charge_now": would_charge_now,
        "next_charge_start": upcoming[0]["planned_start"] if upcoming else None,
        "last_charge_end": upcoming[-1]["planned_end"] if upcoming else None,
    }


def main() -> int:
    output: dict[str, Any] = {
        "method": "recorder-latch-risk-hysteresis-exact-ranked-price-v2",
        "policy_version": "insurance-decision-canary-input-v2",
        "shadow_only": False,
        "feeds_brain4_decisions": True,
        "actuation_path": "binary_sensor.brain4_insurance_canary_charge_request -> Brain4 -> brain4_apply",
    }
    try:
        connection = db_conn()
        cursor = connection.cursor()
        cursor.execute("SELECT UNIX_TIMESTAMP(NOW()), NOW()")
        now_ts, db_now = cursor.fetchone()
        now_ts = float(now_ts)
        now = db_now.replace(tzinfo=LOCAL_TZ)

        source_history = recent_records(cursor, SOURCE)
        source = source_history[0] if source_history else None
        ranked = latest_record(cursor, RANKED)
        prior = latest_record(cursor, SELF)
        battery = latest_record(cursor, BATTERY)
        capacity = latest_record(cursor, CAPACITY)
        efficiency = latest_record(cursor, EFFICIENCY)
        buy_limit_record = latest_record(cursor, BUY_LIMIT)
        charge_power_record = latest_record(cursor, CHARGE_POWER)

        healthy, health_reasons = source_health(source, now_ts)
        ranked_age = record_age_min(ranked, now_ts)
        battery_age = record_age_min(battery, now_ts)
        if not ranked:
            health_reasons.append("ranked_engine_missing")
        elif ranked_age is None or ranked_age > MAX_RANKED_AGE_MIN:
            health_reasons.append("ranked_engine_stale")
        elif str(ranked.get("attrs", {}).get("status") or "").lower() != "ok":
            health_reasons.append("ranked_engine_not_ok")
        if not battery or battery.get("state") in INVALID:
            health_reasons.append("battery_missing")
        elif battery_age is None or battery_age > MAX_BATTERY_AGE_MIN:
            health_reasons.append("battery_stale")
        inputs_healthy = healthy and not health_reasons

        decision_date = now.date().isoformat()
        previous_latched = restore_latch((prior or {}).get("attrs", {}), decision_date)
        entry_count, release_count = consecutive_counts(source_history, now_ts)
        latched, latch_transition = latch_decision(
            previous_latched, entry_count, release_count, inputs_healthy
        )

        source_data = source_values(source) if source else {}
        battery_kwh = as_float((battery or {}).get("state"), source_data.get("source_battery_kwh"))
        capacity_kwh = as_float((capacity or {}).get("state"), 40.0)
        rte = as_float((efficiency or {}).get("state"), 0.88)
        buy_limit = as_float((buy_limit_record or {}).get("state"), 0.20)
        if battery_kwh is None or capacity_kwh is None or rte is None or buy_limit is None:
            raise ValueError("battery/capacity/efficiency/buy-limit input unavailable")

        recommendation = as_float(source_data.get("recommended_grid_kwh"), 0.0) or 0.0
        target_soc = as_float(source_data.get("target_soc_pct"), 0.0) or 0.0
        proposal = bounded_proposal(
            recommendation, target_soc, battery_kwh, capacity_kwh, rte
        )
        charge_power_kw = normalize_charge_power_kw(charge_power_record)
        window_start, window_end = insurance_window(source_data, now)
        raw_slots = ((ranked or {}).get("attrs", {}).get("buy") or {}).get("schedule", [])
        plan = select_ranked_slots(
            raw_slots,
            now,
            proposal["grid_kwh"],
            charge_power_kw,
            buy_limit,
            window_start,
            window_end,
        )

        _entry, _release, target_reached = source_flags(source, now_ts) if source else (False, False, False)
        allowed_to_propose = inputs_healthy and latched and not target_reached and proposal["grid_kwh"] >= 0.1
        would_charge_now = allowed_to_propose and bool(plan["would_charge_now"])
        if not inputs_healthy:
            status = "invalid_hold" if latched else "invalid"
        elif target_reached or proposal["grid_kwh"] < 0.1:
            status = "target_reached"
        elif not latched:
            status = "arming" if entry_count else "monitoring"
        elif plan["uncovered_grid_kwh"] >= proposal["grid_kwh"] - 0.05:
            status = "no_ranked_capacity"
        elif would_charge_now:
            status = "would_charge"
        elif plan["uncovered_grid_kwh"] > 0.05:
            status = "waiting_ranked_buy_partial_plan"
        else:
            status = "waiting_ranked_buy"

        planned_grid = plan["planned_grid_kwh"] if allowed_to_propose else 0.0
        planned_battery_gain = planned_grid * min(max(rte, 0.5), 1.0)
        planned_target_soc = min((battery_kwh + planned_battery_gain) / capacity_kwh * 100.0, 100.0)

        output.update(
            generated_at=now.isoformat(timespec="seconds"),
            decision_date=decision_date,
            status=status,
            source_entity=SOURCE,
            ranked_source_entity=RANKED,
            persistence_backend="Home Assistant Recorder/MariaDB previous attributes",
            latched=latched,
            previous_latched=previous_latched,
            latch_transition=latch_transition,
            entry_consecutive_scans=entry_count,
            release_consecutive_scans=release_count,
            persistence_required_scans=PERSISTENCE_SCANS,
            enter_risk_pct=ENTER_RISK_PCT,
            release_risk_pct=RELEASE_RISK_PCT,
            enter_min_kwh=ENTER_MIN_KWH,
            release_max_kwh=RELEASE_MAX_KWH,
            source_age_min=round(record_age_min(source, now_ts), 1) if source else None,
            ranked_age_min=round(ranked_age, 1) if ranked_age is not None else None,
            ranked_engine_status=(ranked or {}).get("attrs", {}).get("status"),
            ranked_engine_reason=(ranked or {}).get("attrs", {}).get("reason"),
            battery_age_min=round(battery_age, 1) if battery_age is not None else None,
            inputs_healthy=inputs_healthy,
            health_reasons=health_reasons,
            source_shortfall_probability_pct=source_data.get("risk_pct"),
            source_confidence=source_data.get("confidence"),
            source_recommended_grid_kwh=round(recommendation, 3),
            source_target_soc_pct=round(target_soc, 1),
            current_battery_kwh=round(battery_kwh, 3),
            current_soc_pct=round(battery_kwh / capacity_kwh * 100.0, 1),
            battery_capacity_kwh=round(capacity_kwh, 2),
            round_trip_efficiency=round(rte, 3),
            target_reached=target_reached,
            proposed_grid_kwh=round(proposal["grid_kwh"], 3) if allowed_to_propose else 0.0,
            proposed_battery_gain_kwh=round(proposal["battery_gain_kwh"], 3) if allowed_to_propose else 0.0,
            proposed_target_soc_pct=round(proposal["target_soc_pct"], 1) if allowed_to_propose else round(battery_kwh / capacity_kwh * 100.0, 1),
            charge_power_kw=round(charge_power_kw, 2),
            required_charge_minutes=round(proposal["grid_kwh"] / charge_power_kw * 60.0, 1) if allowed_to_propose else 0.0,
            insurance_window_start=window_start.isoformat(timespec="seconds"),
            insurance_window_end=window_end.isoformat(timespec="seconds"),
            buy_limit_aud_per_kwh=round(buy_limit, 4),
            ranked_candidate_count=plan["candidate_count"],
            selected_slot_count=plan["selected_slot_count"] if allowed_to_propose else 0,
            selected_slots=plan["selected_slots"] if allowed_to_propose else [],
            available_ranked_capacity_kwh=round(plan["available_ranked_capacity_kwh"], 3),
            planned_grid_kwh=round(planned_grid, 3),
            planned_battery_gain_kwh=round(planned_battery_gain, 3),
            planned_target_soc_pct=round(planned_target_soc, 1),
            uncovered_grid_kwh=round(plan["uncovered_grid_kwh"], 3) if allowed_to_propose else 0.0,
            estimated_cost_aud=round(plan["estimated_cost_aud"], 3) if allowed_to_propose else 0.0,
            would_charge_now=would_charge_now,
            next_charge_start=plan["next_charge_start"] if allowed_to_propose else None,
            last_charge_end=plan["last_charge_end"] if allowed_to_propose else None,
            error=None,
        )
        cursor.close()
        connection.close()
    except Exception as exc:
        output.update(
            status="invalid",
            inputs_healthy=False,
            would_charge_now=False,
            error=f"{type(exc).__name__}: {exc}",
        )
    print(json.dumps(output, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
