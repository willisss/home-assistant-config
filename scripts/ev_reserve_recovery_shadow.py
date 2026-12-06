#!/usr/bin/env python3
"""Persistent EV reserve-recovery decision shadow.

The engine evaluates a 35% -> 50% reserve-recovery policy and a separate
20% -> 25% anti-stranding tier. It reads Home Assistant Recorder with
SELECT statements only and emits one JSON document on stdout.

It has no Home Assistant token, service call, automation, helper write,
vehicle command, inverter command, or mutable state file. Persistence comes
only from the prior recorded attributes of its own observation entity.
"""

from __future__ import annotations

import bisect
import json
import math
import re
from datetime import datetime, time, timedelta, timezone
from typing import Any


SECRETS = "/config/secrets.yaml"
LOCAL_TZ = timezone(timedelta(hours=10))

SELF = "sensor.ev_reserve_recovery_shadow"
FORECAST = "sensor.amber_general_forecast"
CURRENT_PRICE = "sensor.amber_general_price"
SOC = "sensor.ev_soc_fused"
PLUG = "binary_sensor.ev_plugged_fused"
LOCATION = "device_tracker.eva_location"
TESLAMATE_RUNNING = "binary_sensor.teslamate_running"
LAUNDRY = "sensor.ev_laundry_circuit_status"
TRIP_MODE = "input_boolean.ev_trip_mode"
TRIP_DETECTED = "input_boolean.ev_calendar_trip_detected"
TRIP_START = "input_datetime.ev_calendar_trip_start"
PACK_CAPACITY = "input_number.ev_battery_capacity_estimate"
OPPORTUNITY_TARGET = "input_number.ev_normal_target_soc"
CAR_LIMIT = "number.eva_charge_limit"
CHARGER_ACTUAL_CURRENT = "sensor.eva_teslamate_charger_actual_current"
CHARGER_POWER = "sensor.eva_teslamate_charger_power"
PRICE_LIKELIHOOD = "sensor.brain4_price_likelihood_shadow"
RANKED_REFERENCE = "sensor.brain4_ranked_shadow"
GRID_IMPORT = "sensor.grid_import_power_kw"
BATTERY_POWER = "sensor.fox_invbatpower"
MAX_GRID_DRAW = "input_number.brain4_max_grid_draw_kw"
GRID_MARGIN = "input_number.brain4_grid_cap_margin_kw"

POLICY_REVISION = "ev-recovery-v1"
RECOVERY_ENTRY_SOC = 35.0
RECOVERY_TARGET_SOC = 50.0
EMERGENCY_ENTRY_SOC = 20.0
EMERGENCY_TARGET_SOC = 25.0
ENTRY_RELEASE_SCANS = 2
CHARGE_EFFICIENCY = 0.90
FALLBACK_POWER_KW = 2.30
MAX_SHADOW_AMPS = 12
ACTIVE_LAUNDRY_AMPS = 6
DELIVERY_RESERVE_MIN = 15.0
PREFERRED_CEILING = 0.20
SOFT_CEILING = 0.21
ABSOLUTE_CEILING = 0.25
REPLAN_MIN_SAVING_AUD = 0.10
MIN_SEGMENT_HOLD_MIN = 20.0
MAX_FORECAST_AGE_MIN = 20.0
MAX_FUSED_AGE_MIN = 30.0
MAX_LOCATION_AGE_MIN = 180.0
INVALID = {"", "unknown", "unavailable", "none", "None"}


def parse_attrs(raw: Any) -> dict[str, Any]:
    if isinstance(raw, dict):
        return raw
    if not raw:
        return {}
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, dict) else {}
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


def parse_datetime(value: Any, default_tz: timezone = LOCAL_TZ) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=default_tz)
    except ValueError:
        return None


def parse_interval(row: dict[str, Any], source: str = "forecast") -> dict[str, Any] | None:
    """Parse one Amber interval using exact boundaries.

    ``nem_date`` is treated as an interval end fallback only. A supplied
    ``duration`` is used only to reconstruct a missing start; exact start/end
    always win.
    """
    if not isinstance(row, dict):
        return None
    price = as_float(row.get("per_kwh"), as_float(row.get("price")))
    duration = as_float(row.get("duration"), 30.0)
    start = parse_datetime(row.get("start_time"), timezone.utc)
    end = parse_datetime(row.get("end_time"), timezone.utc)
    if end is None:
        end = parse_datetime(row.get("nem_date"), LOCAL_TZ)
    if start is None and end is not None and duration is not None:
        start = end - timedelta(minutes=duration)
    if start is None or end is None or price is None:
        return None
    if start.second == 1 and start.microsecond == 0:
        start = start.replace(second=0)
    exact_minutes = (end - start).total_seconds() / 60.0
    if exact_minutes <= 0 or exact_minutes > 60:
        return None
    duration_mismatch = (
        duration is not None and abs(float(duration) - exact_minutes) > 1.1
    )
    return {
        "start": start,
        "end": end,
        "price": price,
        "duration_min": exact_minutes,
        "duration_mismatch": duration_mismatch,
        "source": source,
    }


def recovery_window(now: datetime, trip_active: bool = False,
                    trip_start: datetime | None = None) -> dict[str, Any]:
    """Return the anchored overnight episode plus the usable planning start."""
    now = now.astimezone(LOCAL_TZ)
    today = now.date()
    at_0600 = datetime.combine(today, time(6, 0), LOCAL_TZ)
    at_2100 = datetime.combine(today, time(21, 0), LOCAL_TZ)
    if now < at_0600:
        anchor = datetime.combine(today - timedelta(days=1), time(21, 0), LOCAL_TZ)
        planning_start = now
        deadline = at_0600
    elif now < at_2100:
        anchor = at_2100
        planning_start = at_2100
        deadline = datetime.combine(today + timedelta(days=1), time(6, 0), LOCAL_TZ)
    else:
        anchor = at_2100
        planning_start = now
        deadline = datetime.combine(today + timedelta(days=1), time(6, 0), LOCAL_TZ)

    deadline_source = "default_06:00"
    if trip_active and trip_start is not None:
        trip_local = trip_start.astimezone(LOCAL_TZ)
        if now < trip_local < deadline:
            deadline = trip_local
            deadline_source = "active_trip_earlier_than_default"
        elif trip_local >= deadline:
            deadline_source = "default_06:00_trip_later"
        else:
            deadline_source = "default_06:00_trip_invalid_or_past"
    return {
        "anchor": anchor,
        "planning_start": planning_start,
        "deadline": deadline,
        "deadline_source": deadline_source,
    }


def normalize_intervals(
    rows: list[tuple[dict[str, Any], str]],
    planning_start: datetime,
    deadline: datetime,
    now: datetime,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Clip, de-duplicate and de-overlap exact price intervals."""
    parsed: list[dict[str, Any]] = []
    invalid_count = 0
    duration_mismatch_count = 0
    for row, source in rows:
        interval = parse_interval(row, source)
        if interval is None:
            invalid_count += 1
            continue
        duration_mismatch_count += int(interval["duration_mismatch"])
        start = max(interval["start"], planning_start, now)
        end = min(interval["end"], deadline)
        if end <= start:
            continue
        parsed.append({**interval, "start": start, "end": end,
                       "duration_min": (end - start).total_seconds() / 60.0})

    # Current observation wins an exact-boundary duplicate, then lower price is
    # deterministic for conflicting forecast duplicates.
    priority = {"current": 0, "forecast": 1, "history": 2}
    parsed.sort(key=lambda row: (
        row["start"], row["end"], priority.get(row["source"], 9), row["price"]
    ))
    deduped: list[dict[str, Any]] = []
    seen: set[tuple[datetime, datetime]] = set()
    duplicate_count = 0
    for row in parsed:
        key = (row["start"], row["end"])
        if key in seen:
            duplicate_count += 1
            continue
        seen.add(key)
        deduped.append(row)

    normalized: list[dict[str, Any]] = []
    overlap_minutes = 0.0
    gap_minutes = 0.0
    previous_end: datetime | None = None
    for row in deduped:
        start = row["start"]
        end = row["end"]
        if previous_end is not None:
            if start > previous_end:
                gap_minutes += (start - previous_end).total_seconds() / 60.0
            elif start < previous_end:
                overlap = min(previous_end, end) - start
                overlap_minutes += max(overlap.total_seconds() / 60.0, 0.0)
                start = previous_end
        if end <= start:
            continue
        normalized.append({
            **row,
            "start": start,
            "end": end,
            "duration_min": (end - start).total_seconds() / 60.0,
        })
        previous_end = end

    horizon_end = max((row["end"] for row in normalized), default=None)
    return normalized, {
        "raw_row_count": len(rows),
        "valid_interval_count": len(normalized),
        "invalid_interval_count": invalid_count,
        "duration_mismatch_count": duration_mismatch_count,
        "duplicate_interval_count": duplicate_count,
        "overlap_removed_minutes": round(overlap_minutes, 1),
        "gap_minutes": round(gap_minutes, 1),
        "forecast_horizon_end": horizon_end.isoformat() if horizon_end else None,
        "forecast_complete_to_deadline": bool(
            horizon_end and horizon_end >= deadline - timedelta(minutes=1)
        ),
    }


def energy_to_target(soc_pct: float, target_pct: float, capacity_kwh: float,
                     efficiency: float = CHARGE_EFFICIENCY) -> dict[str, float]:
    stored = max(target_pct - soc_pct, 0.0) / 100.0 * max(capacity_kwh, 0.0)
    efficiency = min(max(efficiency, 0.5), 1.0)
    return {
        "stored_kwh": stored,
        "grid_kwh": stored / efficiency,
    }


def planning_power_kw(power_samples: list[tuple[float, float]]) -> tuple[float, str, int]:
    """Conservative P20 from observed 11.5-12.5 A sessions, capped at fallback."""
    valid = sorted(
        power for amps, power in power_samples
        if 11.5 <= amps <= 12.5 and 0.5 <= power <= 4.0
    )
    if not valid:
        return FALLBACK_POWER_KW, "fallback_2.3kw", 0
    index = max(int(math.ceil(len(valid) * 0.20)) - 1, 0)
    observed_p20 = valid[index]
    return min(observed_p20, FALLBACK_POWER_KW), "observed_12a_p20_capped", len(valid)


def select_ranked_plan(
    intervals: list[dict[str, Any]],
    requested_grid_kwh: float,
    power_kw: float,
    now: datetime,
) -> dict[str, Any]:
    power_kw = max(power_kw, 0.1)
    energy_minutes = max(requested_grid_kwh, 0.0) / power_kw * 60.0
    coverage_minutes = energy_minutes + (DELIVERY_RESERVE_MIN if energy_minutes > 0 else 0.0)
    tiers = [
        ("preferred", PREFERRED_CEILING),
        ("soft_deadline_fallback", SOFT_CEILING),
        ("absolute_recovery", ABSOLUTE_CEILING),
    ]
    tier_name = "absolute_recovery"
    ceiling = ABSOLUTE_CEILING
    available_minutes = 0.0
    for candidate_name, candidate_ceiling in tiers:
        candidate_minutes = sum(
            row["duration_min"] for row in intervals
            if row["price"] <= candidate_ceiling
        )
        tier_name = candidate_name
        ceiling = candidate_ceiling
        available_minutes = candidate_minutes
        if candidate_minutes + 1e-6 >= coverage_minutes:
            break

    candidates = [row for row in intervals if row["price"] <= ceiling]
    ranked = sorted(candidates, key=lambda row: (row["price"], row["start"]))
    remaining = max(requested_grid_kwh, 0.0)
    selected: list[dict[str, Any]] = []
    estimated_cost = 0.0
    for price_rank, row in enumerate(ranked, start=1):
        if remaining <= 1e-9:
            break
        capacity = power_kw * row["duration_min"] / 60.0
        planned_kwh = min(capacity, remaining)
        planned_minutes = planned_kwh / power_kw * 60.0
        planned_end = row["start"] + timedelta(minutes=planned_minutes)
        selected.append({
            "start": row["start"].isoformat(timespec="seconds"),
            "end": row["end"].isoformat(timespec="seconds"),
            "planned_start": row["start"].isoformat(timespec="seconds"),
            "planned_end": planned_end.isoformat(timespec="seconds"),
            "price_aud_per_kwh": round(row["price"], 4),
            "price_rank": price_rank,
            "exact_available_minutes": round(row["duration_min"], 1),
            "planned_minutes": round(planned_minutes, 1),
            "planned_grid_kwh": round(planned_kwh, 3),
            "source": row["source"],
        })
        remaining -= planned_kwh
        estimated_cost += planned_kwh * row["price"]

    selected.sort(key=lambda row: row["planned_start"])
    selected_now = any(
        parse_datetime(row["planned_start"]) <= now < parse_datetime(row["planned_end"])
        for row in selected
    )
    upcoming = [
        row for row in selected if parse_datetime(row["planned_end"]) > now
    ]
    planned = max(requested_grid_kwh - max(remaining, 0.0), 0.0)
    weighted_price = estimated_cost / planned if planned > 1e-9 else None
    return {
        "active_ceiling_tier": tier_name,
        "active_ceiling_aud_per_kwh": ceiling,
        "energy_minutes": energy_minutes,
        "delivery_reserve_minutes": DELIVERY_RESERVE_MIN if energy_minutes > 0 else 0.0,
        "required_coverage_minutes": coverage_minutes,
        "eligible_capacity_minutes": available_minutes,
        "coverage_margin_minutes": available_minutes - coverage_minutes,
        "selected_intervals": selected,
        "selected_interval_count": len(selected),
        "planned_grid_kwh": planned,
        "uncovered_grid_kwh": max(remaining, 0.0),
        "estimated_cost_aud": estimated_cost,
        "weighted_price_aud_per_kwh": weighted_price,
        "policy_price_selected_now": selected_now,
        "next_charge_start": upcoming[0]["planned_start"] if upcoming else None,
        "last_charge_end": upcoming[-1]["planned_end"] if upcoming else None,
    }


def _prior_plan_valid(prior: dict[str, Any], context_key: str, now: datetime,
                      requested_grid_kwh: float) -> bool:
    if prior.get("plan_context_key") != context_key:
        return False
    rows = prior.get("selected_intervals")
    if not isinstance(rows, list) or not rows:
        return False
    future_kwh = 0.0
    for row in rows:
        if not isinstance(row, dict):
            return False
        end = parse_datetime(row.get("planned_end"))
        planned = as_float(row.get("planned_grid_kwh"), 0.0) or 0.0
        if end and end > now:
            future_kwh += planned
    return future_kwh + 0.05 >= requested_grid_kwh


def stabilize_plan(new_plan: dict[str, Any], prior: dict[str, Any],
                   context_key: str, now: datetime,
                   requested_grid_kwh: float, current_price: float | None) -> dict[str, Any]:
    """Retain a valid prior plan unless the new one saves at least AUD 0.10."""
    transition = "new_plan"
    hold_until = parse_datetime(prior.get("segment_hold_until"))
    prior_selected_now = as_bool(prior.get("policy_price_selected_now"))
    hard_price_ok = current_price is not None and current_price <= ABSOLUTE_CEILING
    hard_price_violation = prior_selected_now and not hard_price_ok
    if (
        prior_selected_now and hold_until and now < hold_until and hard_price_ok
        and prior.get("plan_context_key") == context_key
    ):
        retained = dict(new_plan)
        for key in (
            "active_ceiling_tier", "active_ceiling_aud_per_kwh",
            "selected_intervals", "selected_interval_count",
            "planned_grid_kwh", "uncovered_grid_kwh", "estimated_cost_aud",
            "weighted_price_aud_per_kwh", "next_charge_start", "last_charge_end",
        ):
            if key in prior:
                retained[key] = prior[key]
        retained["policy_price_selected_now"] = True
        retained["plan_transition"] = "retained_minimum_segment_hold"
        retained["segment_hold_until"] = hold_until.isoformat(timespec="seconds")
        return retained

    if hard_price_violation:
        transition = "hard_price_safety_replan"
    elif _prior_plan_valid(prior, context_key, now, requested_grid_kwh):
        prior_cost = as_float(prior.get("estimated_cost_aud"))
        new_cost = as_float(new_plan.get("estimated_cost_aud"))
        if prior_cost is not None and new_cost is not None:
            saving = prior_cost - new_cost
            if saving < REPLAN_MIN_SAVING_AUD:
                retained = dict(new_plan)
                for key in (
                    "active_ceiling_tier", "active_ceiling_aud_per_kwh",
                    "selected_intervals", "selected_interval_count",
                    "planned_grid_kwh", "uncovered_grid_kwh", "estimated_cost_aud",
                    "weighted_price_aud_per_kwh", "next_charge_start", "last_charge_end",
                ):
                    if key in prior:
                        retained[key] = prior[key]
                retained["plan_transition"] = "retained_replan_hysteresis"
                retained["replan_saving_aud"] = round(saving, 3)
                retained["policy_price_selected_now"] = any(
                    parse_datetime(row.get("planned_start")) <= now
                    < parse_datetime(row.get("planned_end"))
                    for row in retained.get("selected_intervals", [])
                    if parse_datetime(row.get("planned_start"))
                    and parse_datetime(row.get("planned_end"))
                )
                new_plan = retained
            else:
                transition = "replanned_material_saving"
                new_plan["replan_saving_aud"] = round(saving, 3)
        else:
            transition = "replanned_prior_cost_invalid"
    elif prior:
        transition = "replanned_context_or_capacity_changed"

    new_plan["plan_transition"] = new_plan.get("plan_transition", transition)
    if new_plan.get("policy_price_selected_now"):
        new_plan["segment_hold_until"] = (
            now + timedelta(minutes=MIN_SEGMENT_HOLD_MIN)
        ).isoformat(timespec="seconds")
    else:
        new_plan["segment_hold_until"] = None
    return new_plan


def latch_state(
    prior: dict[str, Any],
    inputs_healthy: bool,
    soc_pct: float | None,
    now: datetime,
) -> dict[str, Any]:
    revision_matches = prior.get("policy_revision") == POLICY_REVISION
    previous_latched = revision_matches and as_bool(prior.get("recovery_latched"))
    previous_emergency = revision_matches and as_bool(prior.get("emergency_latched"))
    entry_count = int(as_float(prior.get("entry_consecutive_scans"), 0.0) or 0)
    release_count = int(as_float(prior.get("release_consecutive_scans"), 0.0) or 0)
    episode_id = prior.get("recovery_episode_id") if revision_matches else None

    if not inputs_healthy or soc_pct is None:
        return {
            "previous_latched": previous_latched,
            "recovery_latched": previous_latched,
            "emergency_latched": previous_emergency,
            "entry_consecutive_scans": entry_count,
            "release_consecutive_scans": release_count,
            "latch_transition": "invalid_hold" if previous_latched else "invalid",
            "recovery_episode_id": episode_id,
            "restoration_status": (
                "restored" if revision_matches else "policy_revision_mismatch"
            ),
        }

    entry_count = entry_count + 1 if soc_pct <= RECOVERY_ENTRY_SOC else 0
    release_count = release_count + 1 if soc_pct >= RECOVERY_TARGET_SOC else 0
    emergency = previous_emergency
    latched = previous_latched
    transition = "held" if latched else "monitoring"

    if soc_pct <= EMERGENCY_ENTRY_SOC:
        emergency = True
        latched = True
        transition = "emergency_entered" if not previous_emergency else "emergency_held"
    elif emergency and soc_pct >= EMERGENCY_TARGET_SOC:
        emergency = False
        transition = "emergency_target_reached_recovery_continues"

    if not latched and entry_count >= ENTRY_RELEASE_SCANS:
        latched = True
        transition = "entered"
    elif latched and release_count >= ENTRY_RELEASE_SCANS:
        latched = False
        emergency = False
        transition = "released"
    elif not latched and entry_count == 1:
        transition = "arming"
    elif latched and release_count == 1:
        transition = "release_pending"

    if latched and not episode_id:
        episode_id = now.astimezone(LOCAL_TZ).strftime("%Y%m%dT%H%M%S%z")
    return {
        "previous_latched": previous_latched,
        "recovery_latched": latched,
        "emergency_latched": emergency,
        "entry_consecutive_scans": entry_count,
        "release_consecutive_scans": release_count,
        "latch_transition": transition,
        "recovery_episode_id": episode_id,
        "restoration_status": (
            "restored" if revision_matches else "policy_revision_mismatch"
        ),
    }


def evaluate_policy(observation: dict[str, Any], prior: dict[str, Any],
                    now: datetime) -> dict[str, Any]:
    """Pure policy evaluator used by both live IO and replay/oracle tests."""
    now = now.astimezone(LOCAL_TZ)
    health_reasons: list[str] = []
    health_warnings: list[str] = []
    soc = as_float(observation.get("soc_pct"))
    soc_age = as_float(observation.get("soc_age_min"))
    plug_state = str(observation.get("plug_state") or "unknown")
    plug_age = as_float(observation.get("plug_age_min"))
    location_state = str(observation.get("location_state") or "unknown")
    location_age = as_float(observation.get("location_age_min"))
    forecast_age = as_float(observation.get("forecast_age_min"))
    current_price = as_float(observation.get("current_price"))
    teslamate_running = as_bool(observation.get("teslamate_running"))

    if soc is None or not 0 <= soc <= 100:
        health_reasons.append("soc_invalid")
    if soc_age is None or soc_age > MAX_FUSED_AGE_MIN:
        health_reasons.append("soc_stale")
    if plug_state not in {"on", "off"}:
        health_reasons.append("plug_invalid")
    if plug_age is None or plug_age > MAX_FUSED_AGE_MIN:
        health_reasons.append("plug_stale")
    if not teslamate_running:
        health_reasons.append("teslamate_not_running")
    if location_state not in {"home", "not_home", "away"}:
        health_reasons.append("location_invalid")
    if location_age is None or location_age > MAX_LOCATION_AGE_MIN:
        health_reasons.append("location_stale")
    if forecast_age is None or forecast_age > MAX_FORECAST_AGE_MIN:
        health_reasons.append("forecast_stale")
    if current_price is None:
        health_reasons.append("current_price_invalid")
    laundry = str(observation.get("laundry_status") or "unknown")
    if laundry not in {"Idle", "Active", "Heavy"}:
        health_reasons.append("laundry_status_invalid")

    if as_bool(observation.get("plug_disagreement")):
        health_warnings.append("plug_sources_disagree_fused_source_used")
    if as_bool(observation.get("soc_disagreement")):
        health_reasons.append("soc_sources_disagree")
    requested_amps = as_float(observation.get("requested_amps"))
    if requested_amps is not None and requested_amps > MAX_SHADOW_AMPS:
        health_warnings.append("requested_current_above_12a_shadow_ceiling")

    inputs_healthy = not health_reasons
    latch = latch_state(prior, inputs_healthy, soc, now)

    trip_active = as_bool(observation.get("trip_mode")) or as_bool(
        observation.get("trip_detected")
    )
    trip_start = parse_datetime(observation.get("trip_start"))
    window = recovery_window(now, trip_active, trip_start)

    pack_capacity = as_float(observation.get("pack_capacity_kwh"), 70.0) or 70.0
    opportunity_target = as_float(observation.get("opportunity_target_soc"), 80.0) or 80.0
    car_limit = as_float(observation.get("car_limit_soc"))
    power_12a = as_float(observation.get("planning_power_12a_kw"), FALLBACK_POWER_KW)
    if power_12a is None or power_12a <= 0:
        power_12a = FALLBACK_POWER_KW
    planned_amps = ACTIVE_LAUNDRY_AMPS if laundry == "Active" else MAX_SHADOW_AMPS
    if laundry == "Heavy":
        planned_amps = 0
    planned_power = power_12a * planned_amps / MAX_SHADOW_AMPS if planned_amps else 0.0

    recovery_energy = energy_to_target(
        soc if soc is not None else RECOVERY_TARGET_SOC,
        RECOVERY_TARGET_SOC,
        pack_capacity,
    )
    emergency_energy = energy_to_target(
        soc if soc is not None else EMERGENCY_TARGET_SOC,
        EMERGENCY_TARGET_SOC,
        pack_capacity,
    )
    opportunity_energy = energy_to_target(
        soc if soc is not None else opportunity_target,
        opportunity_target,
        pack_capacity,
    )

    rows: list[tuple[dict[str, Any], str]] = []
    current_row = observation.get("current_price_row")
    if isinstance(current_row, dict):
        current_row = dict(current_row)
        row_price = as_float(current_row.get("per_kwh"), as_float(current_row.get("price")))
        if (
            current_price is not None and row_price is not None
            and abs(current_price - row_price) > 0.005
        ):
            health_warnings.append("current_price_row_disagreement_actual_used")
        if current_price is not None:
            current_row["per_kwh"] = current_price
        rows.append((current_row, "current"))
    rows.extend(
        (row, "forecast")
        for row in observation.get("forecast_rows", [])
        if isinstance(row, dict)
    )
    intervals, interval_health = normalize_intervals(
        rows, window["planning_start"], window["deadline"], now
    )

    planning_request = (
        emergency_energy["grid_kwh"]
        if latch["emergency_latched"]
        else recovery_energy["grid_kwh"]
    )
    effective_power = planned_power if planned_power > 0 else power_12a
    plan = select_ranked_plan(intervals, planning_request, effective_power, now)
    if latch["emergency_latched"] and planning_request > 0:
        emergency_minutes = planning_request / max(effective_power, 0.1) * 60.0
        emergency_end = now + timedelta(minutes=emergency_minutes)
        estimated_cost = (
            planning_request * current_price if current_price is not None else None
        )
        plan = {
            **plan,
            "active_ceiling_tier": "emergency_immediate_no_price_ceiling",
            "active_ceiling_aud_per_kwh": None,
            "energy_minutes": emergency_minutes,
            "required_coverage_minutes": emergency_minutes,
            "selected_intervals": [{
                "start": now.isoformat(timespec="seconds"),
                "end": emergency_end.isoformat(timespec="seconds"),
                "planned_start": now.isoformat(timespec="seconds"),
                "planned_end": emergency_end.isoformat(timespec="seconds"),
                "price_aud_per_kwh": (
                    round(current_price, 4) if current_price is not None else None
                ),
                "price_rank": 1,
                "exact_available_minutes": round(emergency_minutes, 1),
                "planned_minutes": round(emergency_minutes, 1),
                "planned_grid_kwh": round(planning_request, 3),
                "source": "emergency_current_price_assumption",
            }],
            "selected_interval_count": 1,
            "planned_grid_kwh": planning_request,
            "uncovered_grid_kwh": 0.0,
            "estimated_cost_aud": estimated_cost,
            "weighted_price_aud_per_kwh": current_price,
            "policy_price_selected_now": True,
            "next_charge_start": now.isoformat(timespec="seconds"),
            "last_charge_end": emergency_end.isoformat(timespec="seconds"),
        }

    vehicle_episode = observation.get("vehicle_episode_id") or "unknown"
    target_soc = (
        EMERGENCY_TARGET_SOC if latch["emergency_latched"]
        else RECOVERY_TARGET_SOC if latch["recovery_latched"]
        else opportunity_target
    )
    context_key = "|".join([
        POLICY_REVISION,
        str(latch.get("recovery_episode_id") or "none"),
        window["anchor"].isoformat(timespec="minutes"),
        window["deadline"].isoformat(timespec="minutes"),
        str(vehicle_episode),
        f"{target_soc:.1f}",
    ])
    plan = stabilize_plan(
        plan, prior if isinstance(prior, dict) else {}, context_key, now,
        planning_request, current_price,
    )

    at_home = location_state == "home"
    plugged = plug_state == "on"
    vehicle_ready = inputs_healthy and at_home and plugged
    circuit_blocked = laundry == "Heavy"
    car_limit_mismatch = car_limit is None or car_limit + 0.1 < target_soc
    source_coordination_ready = as_bool(observation.get("source_coordination_ready"))
    source_block_reason = (
        "ready" if source_coordination_ready else "site_coordinator_not_deployed"
    )
    policy_selected_now = bool(plan.get("policy_price_selected_now"))

    latest_start = window["deadline"] - timedelta(
        minutes=(plan["energy_minutes"] + DELIVERY_RESERVE_MIN)
        if planning_request > 0 else 0.0
    )
    forecast_complete = interval_health["forecast_complete_to_deadline"]

    blocking_reasons: list[str] = []
    if not inputs_healthy:
        blocking_reasons.extend(health_reasons)
    if not at_home or not plugged:
        blocking_reasons.append("vehicle_not_home_and_plugged")
    if circuit_blocked:
        blocking_reasons.append("laundry_heavy")
    if car_limit_mismatch:
        blocking_reasons.append("car_limit_below_policy_target")
    if not source_coordination_ready:
        blocking_reasons.append("source_coordination_not_ready")
    if plan["uncovered_grid_kwh"] > 0.05:
        blocking_reasons.append("forecast_capacity_uncovered")

    policy_would_charge_now = (
        inputs_healthy
        and latch["recovery_latched"]
        and vehicle_ready
        and not circuit_blocked
        and not car_limit_mismatch
        and (
            latch["emergency_latched"]
            or policy_selected_now
        )
    )
    would_charge_now = policy_would_charge_now and source_coordination_ready
    policy_would_command_amps = planned_amps if policy_would_charge_now else 0
    would_command_amps = planned_amps if would_charge_now else 0

    if not inputs_healthy:
        status = "invalid_hold" if latch["recovery_latched"] else "invalid"
    elif soc is not None and soc >= RECOVERY_TARGET_SOC and not latch["recovery_latched"]:
        status = "target_reached"
    elif not latch["recovery_latched"]:
        status = "arming" if latch["entry_consecutive_scans"] else "monitoring"
    elif not vehicle_ready:
        status = "latched_waiting_vehicle"
    elif circuit_blocked:
        status = "circuit_blocked"
    elif car_limit_mismatch:
        status = "latched_waiting_car_limit"
    elif latch["emergency_latched"]:
        status = (
            "emergency_would_charge" if would_charge_now
            else "emergency_waiting_source_coordination"
        )
    elif plan["uncovered_grid_kwh"] > 0.05 and now >= latest_start:
        status = "deadline_uncovered"
    elif not forecast_complete:
        status = "latched_waiting_forecast"
    elif policy_selected_now and not source_coordination_ready:
        status = "latched_waiting_source_coordination"
    elif would_charge_now:
        status = "would_recover"
    else:
        status = "latched_waiting_price"

    grid_import = as_float(observation.get("grid_import_kw"))
    battery_power = as_float(observation.get("battery_power_kw"))
    max_grid = as_float(observation.get("max_grid_draw_kw"), 10.0) or 10.0
    grid_margin = as_float(observation.get("grid_margin_kw"), 1.0) or 1.0
    measured_ev_kw = as_float(observation.get("measured_ev_kw"), 0.0) or 0.0
    site_base = (
        grid_import + battery_power - measured_ev_kw
        if grid_import is not None and battery_power is not None
        else None
    )
    projected_import = (
        max(site_base, 0.0) + planned_power if site_base is not None else None
    )
    site_headroom = (
        max_grid - grid_margin - projected_import
        if projected_import is not None else None
    )

    selected = plan.get("selected_intervals", [])
    planned_grid = as_float(plan.get("planned_grid_kwh"), 0.0) or 0.0
    planned_target = (
        min(
            (soc or 0.0) + planned_grid * CHARGE_EFFICIENCY
            / pack_capacity * 100.0,
            target_soc,
        )
        if pack_capacity > 0 else soc
    )
    ranked_reference = observation.get("ranked_reference") or {}
    likelihood = observation.get("price_likelihood") or {}

    return {
        "generated_at": now.isoformat(timespec="seconds"),
        "method": "recorder-persistent-exact-interval-ev-recovery-shadow",
        "policy_revision": POLICY_REVISION,
        "shadow_only": True,
        "feeds_ev_control": False,
        "feeds_brain4_decisions": False,
        "actuation_path": "none",
        "status": status,
        "inputs_healthy": inputs_healthy,
        "health_reasons": health_reasons,
        "health_warnings": health_warnings,
        "blocking_reasons": sorted(set(blocking_reasons)),
        **latch,
        "entry_soc_pct": RECOVERY_ENTRY_SOC,
        "recovery_target_soc": RECOVERY_TARGET_SOC,
        "emergency_entry_soc": EMERGENCY_ENTRY_SOC,
        "emergency_target_soc": EMERGENCY_TARGET_SOC,
        "opportunity_target_soc": opportunity_target,
        "effective_policy_target_soc": target_soc,
        "current_soc_pct": soc,
        "soc_source": observation.get("soc_source"),
        "soc_age_min": soc_age,
        "plug_state": plug_state,
        "plug_source": observation.get("plug_source"),
        "plug_age_min": plug_age,
        "plug_disagreement": as_bool(observation.get("plug_disagreement")),
        "home_state": location_state,
        "location_age_min": location_age,
        "teslamate_running": teslamate_running,
        "vehicle_ready": vehicle_ready,
        "vehicle_episode_id": vehicle_episode,
        "trip_active": trip_active,
        "trip_start": trip_start.isoformat() if trip_start else None,
        "deadline_source": window["deadline_source"],
        "laundry_status": laundry,
        "planned_amps": planned_amps,
        "hard_max_amps": MAX_SHADOW_AMPS,
        "car_limit_soc": car_limit,
        "car_limit_mismatch": car_limit_mismatch,
        "pack_capacity_kwh": round(pack_capacity, 2),
        "charge_efficiency": CHARGE_EFFICIENCY,
        "planning_power_12a_kw": round(power_12a, 3),
        "planning_power_kw": round(planned_power, 3),
        "planning_power_source": observation.get("planning_power_source"),
        "planning_power_sample_count": int(
            as_float(observation.get("planning_power_sample_count"), 0.0) or 0
        ),
        "recovery_stored_kwh": round(recovery_energy["stored_kwh"], 3),
        "recovery_grid_kwh": round(recovery_energy["grid_kwh"], 3),
        "emergency_grid_kwh": round(emergency_energy["grid_kwh"], 3),
        "ordinary_opportunity_stored_kwh": round(opportunity_energy["stored_kwh"], 3),
        "ordinary_opportunity_kwh": round(opportunity_energy["grid_kwh"], 3),
        "recovery_window_start": window["anchor"].isoformat(timespec="seconds"),
        "planning_window_start": window["planning_start"].isoformat(timespec="seconds"),
        "deadline_at": window["deadline"].isoformat(timespec="seconds"),
        "latest_start_at": latest_start.isoformat(timespec="seconds"),
        "forecast_age_min": forecast_age,
        **interval_health,
        "preferred_ceiling_aud_per_kwh": PREFERRED_CEILING,
        "soft_ceiling_aud_per_kwh": SOFT_CEILING,
        "absolute_ceiling_aud_per_kwh": ABSOLUTE_CEILING,
        **plan,
        "plan_context_key": context_key,
        "planned_target_soc_pct": round(planned_target, 1) if planned_target is not None else None,
        "required_source": "grid_import",
        "required_work_mode": "site_coordinator_managed_grid_supply",
        "source_coordination_ready": source_coordination_ready,
        "source_coordination_reason": source_block_reason,
        "projected_ev_kw": round(planned_power, 3),
        "site_base_kw": round(site_base, 3) if site_base is not None else None,
        "projected_site_import_kw": (
            round(projected_import, 3) if projected_import is not None else None
        ),
        "site_headroom_kw": round(site_headroom, 3) if site_headroom is not None else None,
        "max_grid_draw_kw": max_grid,
        "grid_margin_kw": grid_margin,
        "policy_would_charge_now": policy_would_charge_now,
        "would_charge_now": would_charge_now,
        "policy_would_command_amps": policy_would_command_amps,
        "would_command_amps": would_command_amps,
        "ranked_reference_entity": RANKED_REFERENCE,
        "ranked_reference_status": ranked_reference.get("status"),
        "ranked_reference_buy_schedule": (
            (ranked_reference.get("buy") or {}).get("schedule", [])
            if isinstance(ranked_reference, dict) else []
        ),
        "legacy_ranked_timing_used": False,
        "price_shadow_confidence": (
            likelihood.get("confidence") if isinstance(likelihood, dict) else None
        ),
        "price_shadow_buy_below_10c_probability_pct": (
            likelihood.get("buy_below_10c_probability_pct")
            if isinstance(likelihood, dict) else None
        ),
        "error": None,
    }


def db_conn():
    import MySQLdb
    import yaml
    from urllib.parse import unquote, urlparse

    url = yaml.safe_load(open(SECRETS, encoding="utf-8")).get("recorder_db_url")
    if not url:
        raise RuntimeError("no recorder_db_url")
    url = re.sub(r"^mysql\+[a-z]+://", "mysql://", url)
    parsed = urlparse(url)
    return MySQLdb.connect(
        host=parsed.hostname,
        port=parsed.port or 3306,
        user=unquote(parsed.username or ""),
        passwd=unquote(parsed.password or ""),
        db=(parsed.path or "/").lstrip("/"),
    )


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
    return {
        "state": str(row[0]),
        "ts": float(row[1]),
        "attrs": parse_attrs(row[2]),
    }


def history_records(cursor, entity_id: str, days: int = 14,
                    limit: int = 500) -> list[dict[str, Any]]:
    cursor.execute(
        """SELECT s.state, s.last_updated_ts, sa.shared_attrs
           FROM states s
           JOIN states_meta sm ON sm.metadata_id = s.metadata_id
           LEFT JOIN state_attributes sa ON sa.attributes_id = s.attributes_id
           WHERE sm.entity_id = %s
             AND s.last_updated_ts >= UNIX_TIMESTAMP(NOW() - INTERVAL %s DAY)
           ORDER BY s.last_updated_ts DESC LIMIT %s""",
        (entity_id, days, limit),
    )
    return [
        {"state": str(state), "ts": float(ts), "attrs": parse_attrs(attrs)}
        for state, ts, attrs in cursor.fetchall()
    ]


def age_min(record: dict[str, Any] | None, now_ts: float) -> float | None:
    return (
        max((now_ts - float(record["ts"])) / 60.0, 0.0)
        if record else None
    )


def fused_age_min(record: dict[str, Any] | None, now_ts: float) -> float | None:
    if not record:
        return None
    record_age = age_min(record, now_ts) or 0.0
    source = str(record["attrs"].get("source") or "")
    if source.startswith("fleet"):
        source_age = as_float(record["attrs"].get("fleet_age_s"))
        if source_age is not None:
            return max(record_age, source_age / 60.0)
    return record_age


def vehicle_episode_id(cursor) -> str | None:
    records = history_records(cursor, PLUG, days=30, limit=300)
    chronological = sorted(records, key=lambda row: row["ts"])
    previous: str | None = None
    episode_ts: float | None = None
    for row in chronological:
        state = row["state"]
        if state not in {"on", "off"}:
            continue
        if state == "on" and previous != "on":
            episode_ts = row["ts"]
        previous = state
    if episode_ts is None:
        return None
    return datetime.fromtimestamp(
        episode_ts, timezone.utc
    ).astimezone(LOCAL_TZ).isoformat(timespec="seconds")


def observed_power_samples(cursor) -> tuple[list[tuple[float, float]], str]:
    currents = sorted(
        (
            (row["ts"], value)
            for row in history_records(cursor, CHARGER_ACTUAL_CURRENT, days=14, limit=800)
            if (value := as_float(row["state"])) is not None
        ),
        key=lambda pair: pair[0],
    )
    powers = sorted(
        (
            (row["ts"], value)
            for row in history_records(cursor, CHARGER_POWER, days=14, limit=800)
            if (value := as_float(row["state"])) is not None
        ),
        key=lambda pair: pair[0],
    )
    if not currents or not powers:
        return [], "no_recent_physical_samples"
    current_ts = [pair[0] for pair in currents]
    samples: list[tuple[float, float]] = []
    for ts, power in powers:
        index = bisect.bisect_right(current_ts, ts) - 1
        if index >= 0 and ts - currents[index][0] <= 1800:
            samples.append((currents[index][1], power))
    return samples, "paired_teslamate_current_power"


def main() -> int:
    base = {
        "generated_at": datetime.now(LOCAL_TZ).isoformat(timespec="seconds"),
        "method": "recorder-persistent-exact-interval-ev-recovery-shadow",
        "policy_revision": POLICY_REVISION,
        "shadow_only": True,
        "feeds_ev_control": False,
        "feeds_brain4_decisions": False,
        "actuation_path": "none",
    }
    try:
        connection = db_conn()
        cursor = connection.cursor()
        cursor.execute("SELECT UNIX_TIMESTAMP(NOW()), NOW()")
        now_ts, db_now = cursor.fetchone()
        now_ts = float(now_ts)
        now = db_now.replace(tzinfo=LOCAL_TZ)

        entities = [
            SELF, FORECAST, CURRENT_PRICE, SOC, PLUG, LOCATION,
            TESLAMATE_RUNNING, LAUNDRY, TRIP_MODE, TRIP_DETECTED, TRIP_START,
            PACK_CAPACITY, OPPORTUNITY_TARGET, CAR_LIMIT, PRICE_LIKELIHOOD,
            RANKED_REFERENCE, GRID_IMPORT, BATTERY_POWER, MAX_GRID_DRAW,
            GRID_MARGIN, CHARGER_POWER,
        ]
        records = {entity: latest_record(cursor, entity) for entity in entities}
        samples, sample_detail = observed_power_samples(cursor)
        power_kw, power_source, power_count = planning_power_kw(samples)

        soc_record = records[SOC]
        plug_record = records[PLUG]
        forecast_record = records[FORECAST]
        current_record = records[CURRENT_PRICE]
        location_record = records[LOCATION]
        prior = (records[SELF] or {}).get("attrs", {})
        soc_attrs = (soc_record or {}).get("attrs", {})
        plug_attrs = (plug_record or {}).get("attrs", {})

        fleet_soc = as_float(soc_attrs.get("fleet_raw"))
        teslamate_soc = as_float(soc_attrs.get("teslamate_raw"))
        soc_disagreement = (
            fleet_soc is not None and teslamate_soc is not None
            and abs(fleet_soc - teslamate_soc) > 2.0
        )
        current_row = dict((current_record or {}).get("attrs", {}))
        if "per_kwh" not in current_row and current_record:
            current_row["per_kwh"] = as_float(current_record["state"])

        observation = {
            "soc_pct": as_float((soc_record or {}).get("state")),
            "soc_source": soc_attrs.get("source"),
            "soc_age_min": fused_age_min(soc_record, now_ts),
            "soc_disagreement": soc_disagreement,
            "plug_state": (plug_record or {}).get("state"),
            "plug_source": plug_attrs.get("source"),
            "plug_age_min": fused_age_min(plug_record, now_ts),
            "plug_disagreement": plug_attrs.get("disagreement"),
            "location_state": (location_record or {}).get("state"),
            "location_age_min": age_min(location_record, now_ts),
            "teslamate_running": (records[TESLAMATE_RUNNING] or {}).get("state"),
            "laundry_status": (records[LAUNDRY] or {}).get("state"),
            "trip_mode": (records[TRIP_MODE] or {}).get("state"),
            "trip_detected": (records[TRIP_DETECTED] or {}).get("state"),
            "trip_start": (records[TRIP_START] or {}).get("state"),
            "pack_capacity_kwh": as_float((records[PACK_CAPACITY] or {}).get("state"), 70.0),
            "opportunity_target_soc": as_float(
                (records[OPPORTUNITY_TARGET] or {}).get("state"), 80.0
            ),
            "car_limit_soc": as_float((records[CAR_LIMIT] or {}).get("state")),
            "requested_amps": None,
            "current_price": as_float((current_record or {}).get("state")),
            "current_price_row": current_row,
            "forecast_rows": (
                (forecast_record or {}).get("attrs", {}).get("forecasts", []) or []
            ),
            "forecast_age_min": age_min(forecast_record, now_ts),
            "planning_power_12a_kw": power_kw,
            "planning_power_source": f"{power_source}:{sample_detail}",
            "planning_power_sample_count": power_count,
            "vehicle_episode_id": vehicle_episode_id(cursor),
            "price_likelihood": (records[PRICE_LIKELIHOOD] or {}).get("attrs", {}),
            "ranked_reference": (records[RANKED_REFERENCE] or {}).get("attrs", {}),
            "grid_import_kw": as_float((records[GRID_IMPORT] or {}).get("state")),
            "battery_power_kw": as_float((records[BATTERY_POWER] or {}).get("state")),
            "measured_ev_kw": as_float((records[CHARGER_POWER] or {}).get("state"), 0.0),
            "max_grid_draw_kw": as_float((records[MAX_GRID_DRAW] or {}).get("state"), 10.0),
            "grid_margin_kw": as_float((records[GRID_MARGIN] or {}).get("state"), 1.0),
            # Deliberately false until a separately approved site coordinator exists.
            "source_coordination_ready": False,
        }
        output = evaluate_policy(observation, prior, now)
        cursor.close()
        connection.close()
    except Exception as exc:
        output = {
            **base,
            "status": "invalid",
            "inputs_healthy": False,
            "would_charge_now": False,
            "would_command_amps": 0,
            "error": f"{type(exc).__name__}: {exc}",
        }
    print(json.dumps(output, separators=(",", ":"), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
