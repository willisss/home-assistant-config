"""
Builder for the Brain v4 Lovelace dashboard.

Run: python dashboards/brain4_shadow.build.py
Outputs: dashboards/brain4_shadow.json (full .storage payload)

The dashboard has 7 tabs:
  1. Overview     - quick health & decision
  2. Forecasting  - amber + solcast outlook
  3. Reasoning    - bridge maths, gates, agreement
  4. Solar        - PV live + forecast
  5. Costs        - cost basis & profit
  6. Controls     - all switches & tunables
  7. Grid         - DNSP voltage evidence

Uses mushroom-* cards (HACS lovelace-mushroom) for tiles/chips and
apexcharts-card (HACS) for forecast plots. Standard `entities` cards
for parameter lists.
"""
import json
import time
from pathlib import Path

OUT = Path("/config/scripts/brain4_shadow.json")

# ---------- helpers ----------
def title(text, icon=None, sub=None):
    c = {"type": "heading", "heading": text, "heading_style": "title"}
    if icon: c["icon"] = icon
    return c

def subtitle(text):
    return {"type": "heading", "heading": text, "heading_style": "subtitle"}

def chips(chip_list):
    return {"type": "custom:mushroom-chips-card", "chips": chip_list}

def chip_template(content, icon=None, icon_color=None, tap=None):
    c = {"type": "template", "content": content}
    if icon: c["icon"] = icon
    if icon_color: c["icon_color"] = icon_color
    if tap: c["tap_action"] = tap
    return c

def chip_entity(entity, icon=None, icon_color=None):
    c = {"type": "entity", "entity": entity}
    if icon: c["icon"] = icon
    if icon_color: c["icon_color"] = icon_color
    return c

def m_template(primary, secondary, icon, icon_color, entity=None, tap_more=False):
    card = {
        "type": "custom:mushroom-template-card",
        "primary": primary,
        "secondary": secondary,
        "icon": icon,
        "icon_color": icon_color,
        "fill_container": True,
    }
    if entity:
        card["entity"] = entity
        if tap_more:
            card["tap_action"] = {"action": "more-info"}
    return card

def m_entity(entity, name=None, icon=None, color=None):
    c = {"type": "custom:mushroom-entity-card", "entity": entity, "fill_container": True}
    if name: c["name"] = name
    if icon: c["icon"] = icon
    if color: c["icon_color"] = color
    return c

def entities(title_text, ents, state_color=True):
    return {
        "type": "entities",
        "title": title_text,
        "show_header_toggle": False,
        "state_color": state_color,
        "entities": ents,
    }

def history(title_text, ents, hours=24):
    return {
        "type": "history-graph",
        "title": title_text,
        "hours_to_show": hours,
        "entities": [{"entity": e} if isinstance(e, str) else e for e in ents],
    }

def stat(title_text, ent, period="day", stat_type="mean"):
    return {
        "type": "statistic",
        "entity": ent,
        "name": title_text,
        "period": {"calendar": {"period": period}},
        "stat_type": stat_type,
    }

def gauge(entity, name, min_v, max_v, severity=None):
    c = {"type": "gauge", "entity": entity, "name": name, "min": min_v, "max": max_v}
    if severity: c["severity"] = severity
    return c

def section(cards):
    return {"type": "grid", "cards": cards}

def view(title_text, path, icon, sections):
    return {
        "title": title_text,
        "path": path,
        "icon": icon,
        "type": "sections",
        "max_columns": 3,
        "sections": [section(c) for c in sections],
    }

# ============================================================
# TAB 1: OVERVIEW
# ============================================================
overview_decision = m_template(
    primary="{{ states('sensor.brain4_decision') }}",
    secondary="Effective: {{ states('sensor.brain4_effective_desired_mode') }} Â· Fox: {{ states('select.fox_work_mode') }}",
    icon="mdi:brain",
    icon_color=(
        "{% set d = states('sensor.brain4_decision') %}"
        "{% if d == 'Force Charge' %}red"
        "{% elif d in ['Self Use','Feed-in First'] %}green"
        "{% elif d == 'Backup Mode' %}orange"
        "{% else %}grey{% endif %}"
    ),
    entity="sensor.brain4_decision",
    tap_more=True,
)

overview_health_chips = chips([
    chip_template(
        content="Armed",
        icon="mdi:shield-check",
        icon_color="{% if is_state('input_boolean.brain4_controller_armed','on') %}green{% else %}red{% endif %}",
        tap={"action": "toggle"},
    ),
    chip_entity("input_boolean.brain4_cutover_master", icon_color="green"),
    chip_template(
        content="Data Fresh",
        icon="mdi:database-check",
        icon_color="{% if is_state('sensor.brain4_data_fresh','True') %}green{% else %}orange{% endif %}",
    ),
    chip_template(
        content="Write Gate",
        icon="mdi:gate",
        icon_color="{% if is_state('sensor.brain4_write_gate_open','True') %}green{% else %}grey{% endif %}",
    ),
    chip_template(
        content="Cost Basis",
        icon="mdi:currency-usd",
        icon_color="{% if is_state('input_boolean.brain4_cost_basis_valid','on') %}green{% else %}red{% endif %}",
    ),
    chip_template(
        content="Grid",
        icon="mdi:transmission-tower",
        icon_color="{% if is_state('binary_sensor.brain4_grid_health_problem','off') %}green{% else %}red{% endif %}",
    ),
])

overview_reason = {
    "type": "markdown",
    "content": (
        "### Current reasoning\n"
        "**{{ states('sensor.brain4_reason') }}**\n\n"
        "_Last action:_ `{{ states('input_text.brain4_last_action') }}` "
        "at {{ states('input_datetime.brain4_last_action_at') }}\n\n"
        "_Last reason:_ {{ states('input_text.brain4_last_reason') }}\n\n"
        "_Last mode change:_ {{ states('input_datetime.brain4_last_mode_change') }}"
    ),
}

overview_now_state = entities("Now state", [
    {"entity": "sensor.brain4_fast_soc_pct", "name": "Battery SoC"},
    {"entity": "sensor.brain4_battery_soc_kwh", "name": "Battery kWh"},
    {"entity": "sensor.brain4_house_load_rolling_kw", "name": "House load (rolling)"},
    {"entity": "sensor.brain4_grid_draw_kw", "name": "Grid draw"},
    {"entity": "sensor.solcast_pv_forecast_power_now", "name": "Solar power now"},
    {"entity": "sensor.amber_general_price", "name": "Buy price"},
    {"entity": "sensor.amber_feed_in_price", "name": "Sell price"},
])

overview_history = history("Decision (last 12h)", [
    "sensor.brain4_decision",
    "sensor.brain4_effective_desired_mode",
    "select.fox_work_mode",
], hours=12)

overview_view = view("Overview", "overview", "mdi:view-dashboard-variant", [
    [
        title("Brain v4 â€” at a glance", icon="mdi:brain"),
        overview_decision,
        overview_health_chips,
        overview_reason,
    ],
    [overview_now_state],
    [overview_history],
])

# ============================================================
# TAB 2: FORECASTING
# ============================================================
amber_price_chart = {
    "type": "custom:apexcharts-card",
    "header": {"show": True, "title": "Amber price forecast (next ~24h)", "show_states": True, "colorize_states": True},
    "graph_span": "24h",
    "span": {"start": "minute"},
    "yaxis": [{"id": "price", "decimals": 2, "min": "~0", "apex_config": {"title": {"text": "$/kWh"}}}],
    "series": [
        {
            "entity": "sensor.amber_general_price",
            "name": "Buy",
            "yaxis_id": "price",
            "stroke_width": 2,
            "color": "red",
            "data_generator": (
                "return entity.attributes.forecasts.map((f) => "
                "[new Date(f.start_time).getTime(), f.per_kwh]);"
            ),
            "show": {"in_header": "raw"},
        },
        {
            "entity": "sensor.amber_feed_in_price",
            "name": "Sell",
            "yaxis_id": "price",
            "stroke_width": 2,
            "color": "green",
            "data_generator": (
                "return entity.attributes.forecasts.map((f) => "
                "[new Date(f.start_time).getTime(), Math.abs(f.per_kwh)]);"
            ),
            "show": {"in_header": "raw"},
        },
        {
            "entity": "input_number.brain4_buy_limit",
            "name": "Buy limit",
            "yaxis_id": "price",
            "stroke_width": 1,
            "stroke_dash": 5,
            "color": "orange",
            "show": {"in_header": False},
        },
        {
            "entity": "input_number.brain4_sell_hard_limit",
            "name": "Sell hard limit",
            "yaxis_id": "price",
            "stroke_width": 1,
            "stroke_dash": 5,
            "color": "blue",
            "show": {"in_header": False},
        },
    ],
}

solcast_chart = {
    "type": "custom:apexcharts-card",
    "header": {"show": True, "title": "Solcast PV forecast (today)", "show_states": True, "colorize_states": True},
    "graph_span": "30h",
    "span": {"start": "day"},
    "yaxis": [{"id": "kw", "decimals": 1, "min": 0, "apex_config": {"title": {"text": "kW"}}}],
    "series": [
        {
            "entity": "sensor.solcast_pv_forecast_forecast_today",
            "name": "PV estimate",
            "yaxis_id": "kw",
            "type": "area",
            "stroke_width": 2,
            "color": "yellow",
            "opacity": 0.4,
            "data_generator": (
                "return entity.attributes.detailedForecast.map((f) => "
                "[new Date(f.period_start).getTime(), f.pv_estimate]);"
            ),
            "show": {"in_header": "raw"},
        },
    ],
}

forecast_solar_summary = entities("Solar outlook", [
    {"entity": "sensor.solcast_pv_forecast_forecast_today", "name": "Today total"},
    {"entity": "sensor.solcast_pv_forecast_forecast_tomorrow", "name": "Tomorrow total"},
    {"entity": "sensor.solcast_pv_forecast_forecast_remaining_today", "name": "Remaining today"},
    {"entity": "sensor.solcast_pv_forecast_peak_forecast_today", "name": "Peak today"},
    {"entity": "sensor.solcast_pv_forecast_peak_time_today", "name": "Peak time today"},
    {"entity": "sensor.solcast_pv_forecast_power_now", "name": "Power now"},
    {"entity": "sensor.solcast_pv_forecast_power_in_30_minutes", "name": "Power in 30m"},
    {"entity": "sensor.solcast_pv_forecast_power_in_1_hour", "name": "Power in 1h"},
    {"entity": "sensor.solcast_pv_forecast_api_used", "name": "Solcast API used today"},
    {"entity": "sensor.solcast_pv_forecast_api_limit", "name": "Solcast API limit"},
])

forecast_amber_summary = entities("Price now", [
    {"entity": "sensor.amber_general_price", "name": "Buy now"},
    {"entity": "sensor.amber_general_price_descriptor", "name": "Buy descriptor"},
    {"entity": "sensor.amber_feed_in_price", "name": "Sell now"},
    {"entity": "sensor.amber_feed_in_price_descriptor", "name": "Sell descriptor"},
    {"entity": "sensor.amber_renewables", "name": "Renewables %"},
    {"entity": "sensor.brain4_import_price_avg", "name": "Buy 24h avg"},
])

forecast_brain_derived = entities("Brain forecast outputs", [
    {"entity": "sensor.brain4_solar_forecast_next_4h_kwh", "name": "Solar next 4h"},
    {"entity": "sensor.brain4_conservative_solar_until_refill_kwh", "name": "Conservative solar until refill"},
    {"entity": "sensor.brain4_hours_until_refill", "name": "Hours until refill"},
    {"entity": "sensor.brain4_ranked_buy_window", "name": "Ranked buy slots"},
    {"entity": "sensor.brain4_ranked_sell_window", "name": "Ranked sell slots"},
])

forecasting_view = view("Forecasting", "forecasting", "mdi:chart-line", [
    [title("Amber + Solcast forecast", icon="mdi:weather-sunny"), amber_price_chart],
    [solcast_chart],
    [forecast_amber_summary, forecast_solar_summary],
    [forecast_brain_derived],
])

# ============================================================
# TAB 3: REASONING
# ============================================================
reason_md = {
    "type": "markdown",
    "content": (
        "## Why is Brain in `{{ states('sensor.brain4_decision') }}`?\n\n"
        "**Reason:** {{ states('sensor.brain4_reason') }}\n\n"
        "**Effective desired mode:** {{ states('sensor.brain4_effective_desired_mode') }}\n\n"
        "**Bridge:** `{{ states('sensor.brain4_bridge_status') }}` "
        "(gap {{ states('sensor.brain4_bridge_gap_kwh') }} kWh, "
        "required {{ states('sensor.brain4_bridge_required_kwh') }} kWh, "
        "available {{ states('sensor.brain4_bridge_available_kwh') }} kWh)\n\n"
        "**SoC:** {{ states('sensor.brain4_fast_soc_pct') }}% "
        "({{ states('sensor.brain4_battery_soc_kwh') }} kWh) â€” "
        "floor {{ states('sensor.brain4_dynamic_floor_soc') }}% / "
        "{{ states('sensor.brain4_dynamic_reserve_floor_kwh') }} kWh\n\n"
        "**Prices:** buy ${{ states('sensor.brain4_import_price') }} Â· "
        "sell ${{ states('sensor.brain4_export_price') }} Â· "
        "break-even ${{ states('sensor.brain4_effective_sell_break_even') }} Â· "
        "required-sell ${{ states('sensor.brain4_required_profitable_sell_price') }}"
    ),
}

reason_bridge = entities("Bridge maths", [
    {"entity": "sensor.brain4_bridge_status", "name": "Status"},
    {"entity": "sensor.brain4_bridge_required_kwh", "name": "Required kWh"},
    {"entity": "sensor.brain4_bridge_available_kwh", "name": "Available kWh"},
    {"entity": "sensor.brain4_bridge_gap_kwh", "name": "Gap kWh"},
    {"entity": "sensor.brain4_usable_battery_kwh", "name": "Usable battery"},
    {"entity": "sensor.brain4_hours_until_refill", "name": "Hours until refill"},
    {"entity": "sensor.brain4_dynamic_floor_soc", "name": "Dynamic floor SoC %"},
    {"entity": "sensor.brain4_dynamic_reserve_floor_kwh", "name": "Reserve floor kWh"},
    {"entity": "sensor.brain4_house_load_rolling_kw", "name": "House load rolling"},
])

reason_slots = entities("Slot ranking & replacement", [
    {"entity": "sensor.brain4_ranked_buy_window", "name": "Buy slots"},
    {"entity": "sensor.brain4_ranked_sell_window", "name": "Sell slots"},
    {"entity": "sensor.brain4_replacement_risk_acceptable", "name": "Replacement risk acceptable"},
    {"entity": "sensor.brain4_expected_replacement_price", "name": "Expected replacement price"},
    {"entity": "sensor.brain4_required_profitable_sell_price", "name": "Required profit sell price"},
    {"entity": "sensor.brain4_effective_sell_break_even", "name": "Effective break-even"},
    {"entity": "sensor.brain4_sell_floor_soc", "name": "Sell floor SoC"},
])

reason_gates = entities("Gates & freshness", [
    {"entity": "sensor.brain4_data_fresh", "name": "Data fresh"},
    {"entity": "sensor.brain4_write_gate_open", "name": "Write gate open"},
    {"entity": "input_boolean.brain4_cost_basis_valid", "name": "Cost basis valid"},
    {"entity": "input_boolean.brain4_feed_in_first_validated", "name": "Feed-in First validated"},
    {"entity": "input_boolean.brain4_battery_sell_allowed", "name": "Battery sell allowed"},
    {"entity": "input_boolean.brain4_v2_apply_disabled_confirmed", "name": "v2 apply disabled"},
    {"entity": "sensor.brain4_shadow_snapshot", "name": "Shadow snapshot ts"},
    {"entity": "sensor.brain4_weather_forecast_hourly_snapshot", "name": "Weather hourly snapshot"},
])

reason_agreement = entities("Brain v4 vs Brain v2 agreement", [
    {"entity": "sensor.brain4_agrees_with_v2", "name": "Agrees now?"},
    {"entity": "counter.brain4_agree_count", "name": "Today: agree"},
    {"entity": "counter.brain4_disagree_count", "name": "Today: disagree"},
    {"entity": "sensor.arbitrage_brain_v2_decision", "name": "Brain v2 decision"},
    {"entity": "input_text.arbitrage_brain_v2_last_action", "name": "Brain v2 last action"},
])

reason_apply = entities("Apply tracking", [
    {"entity": "counter.brain4_apply_count", "name": "Mode-apply count"},
    {"entity": "counter.brain4_apply_safety_block_count", "name": "Safety intervention count"},
    {"entity": "counter.brain4_apply_cooldown_block_count", "name": "Cooldown skip count"},
    {"entity": "input_datetime.brain4_last_action_at", "name": "Last apply at"},
    {"entity": "input_datetime.brain4_last_mode_change", "name": "Last mode change"},
    {"entity": "input_text.brain4_last_action", "name": "Last action"},
    {"entity": "input_text.brain4_last_reason", "name": "Last reason"},
])

reason_history = history("Decision & price history (24h)", [
    "sensor.brain4_decision",
    "sensor.brain4_effective_desired_mode",
    "sensor.brain4_bridge_gap_kwh",
    "sensor.brain4_import_price",
    "sensor.brain4_export_price",
], hours=24)

reasoning_view = view("Reasoning", "reasoning", "mdi:head-cog-outline", [
    [title("Deep reasoning", icon="mdi:head-cog-outline"), reason_md],
    [reason_bridge, reason_slots],
    [reason_gates, reason_agreement],
    [reason_apply],
    [reason_history],
])

# ============================================================
# TAB 4: SOLAR
# ============================================================
solar_pv_now = m_template(
    primary="{{ ((states('sensor.fox_pv1_power')|float(0) + states('sensor.fox_pv2_power')|float(0) + states('sensor.fox_pv3_power')|float(0) + states('sensor.fox_pv4_power')|float(0)) ) | round(2) }} kW",
    secondary="Live PV across all strings",
    icon="mdi:solar-power-variant",
    icon_color="amber",
)

solar_strings = entities("Per-string PV", [
    {"entity": "sensor.fox_pv1_power", "name": "PV1 power"},
    {"entity": "sensor.fox_pv1_voltage", "name": "PV1 voltage"},
    {"entity": "sensor.fox_pv1_current", "name": "PV1 current"},
    {"entity": "sensor.fox_pv2_power", "name": "PV2 power"},
    {"entity": "sensor.fox_pv2_voltage", "name": "PV2 voltage"},
    {"entity": "sensor.fox_pv2_current", "name": "PV2 current"},
    {"entity": "sensor.fox_pv3_power", "name": "PV3 power"},
    {"entity": "sensor.fox_pv4_power", "name": "PV4 power"},
])

solar_today = entities("Today's solar", [
    {"entity": "sensor.solcast_pv_forecast_forecast_today", "name": "Solcast forecast today"},
    {"entity": "sensor.solcast_pv_forecast_forecast_remaining_today", "name": "Remaining today"},
    {"entity": "sensor.solcast_pv_forecast_peak_forecast_today", "name": "Peak today"},
    {"entity": "sensor.solcast_pv_forecast_peak_time_today", "name": "Peak time today"},
    {"entity": "sensor.fox_feed_in_energy_today", "name": "Feed-in energy today"},
    {"entity": "sensor.fox_feed_in_energy_today_compensation", "name": "Feed-in $ today"},
])

solar_brain_outputs = entities("Brain solar logic", [
    {"entity": "sensor.brain4_solar_forecast_next_4h_kwh", "name": "Solar next 4h"},
    {"entity": "sensor.brain4_conservative_solar_until_refill_kwh", "name": "Conservative solar until refill"},
    {"entity": "sensor.brain4_solar_spill_recommended", "name": "Spill recommended?"},
    {"entity": "input_number.brain4_solar_haircut_pct", "name": "Solar haircut %"},
    {"entity": "input_number.brain4_solar_spill_min_export_price", "name": "Spill min export price"},
    {"entity": "input_number.brain4_solar_spill_soc", "name": "Spill SoC threshold"},
])

solar_history = history("PV strings (24h)", [
    "sensor.fox_pv1_power",
    "sensor.fox_pv2_power",
    "sensor.fox_pv3_power",
    "sensor.fox_pv4_power",
], hours=24)

solar_view = view("Solar", "solar", "mdi:solar-power", [
    [title("Solar â€” live & forecast", icon="mdi:solar-power"), solar_pv_now, solcast_chart],
    [solar_strings, solar_today],
    [solar_brain_outputs],
    [solar_history],
])

# ============================================================
# TAB 5: COSTS & PROFIT
# ============================================================
costs_basis = m_template(
    primary="${{ states('sensor.brain4_cost_basis_per_kwh') }} / kWh",
    secondary=(
        "Stored: ${{ states('input_number.brain4_stored_cost_total') }} Â· "
        "{{ states('input_number.brain4_costed_energy_kwh') }} kWh"
    ),
    icon="mdi:cash-multiple",
    icon_color=(
        "{% if is_state('input_boolean.brain4_cost_basis_valid','on') %}green{% else %}red{% endif %}"
    ),
    entity="sensor.brain4_cost_basis_per_kwh",
    tap_more=True,
)

costs_economics = entities("Trade economics", [
    {"entity": "sensor.brain4_cost_basis_per_kwh", "name": "Cost basis"},
    {"entity": "sensor.brain4_effective_sell_break_even", "name": "Effective break-even"},
    {"entity": "sensor.brain4_required_profitable_sell_price", "name": "Required profit sell"},
    {"entity": "sensor.brain4_expected_replacement_price", "name": "Expected replacement"},
    {"entity": "input_number.brain4_min_profitable_spread", "name": "Min profitable spread"},
    {"entity": "input_number.brain4_round_trip_efficiency", "name": "Round-trip efficiency"},
    {"entity": "input_number.brain4_battery_friction_aud_per_kwh", "name": "Battery friction"},
])

costs_today = entities("Today's $ flow", [
    {"entity": "sensor.fox_grid_consumption_energy_today", "name": "Grid import today"},
    {"entity": "sensor.fox_grid_consumption_energy_today_cost", "name": "Grid import $ today"},
    {"entity": "sensor.fox_feed_in_energy_today", "name": "Feed-in today"},
    {"entity": "sensor.fox_feed_in_energy_today_compensation", "name": "Feed-in $ today"},
    {"entity": "sensor.amber_general_price", "name": "Buy now"},
    {"entity": "sensor.amber_feed_in_price", "name": "Sell now"},
])

costs_basis_state = entities("Cost basis state", [
    {"entity": "input_number.brain4_stored_cost_total", "name": "Stored cost total"},
    {"entity": "input_number.brain4_costed_energy_kwh", "name": "Costed energy"},
    {"entity": "input_number.brain4_last_battery_charge_total_kwh", "name": "Last charge total"},
    {"entity": "input_number.brain4_last_battery_discharge_total_kwh", "name": "Last discharge total"},
    {"entity": "input_datetime.brain4_last_cost_basis_update", "name": "Last update"},
    {"entity": "input_number.brain4_max_charge_delta_kwh", "name": "Max charge delta"},
    {"entity": "input_boolean.brain4_cost_basis_valid", "name": "Cost basis valid"},
    {"entity": "input_boolean.brain4_cost_basis_reanchor_request", "name": "Re-anchor requested"},
])

costs_history = history("Cost basis & prices (48h)", [
    "sensor.brain4_cost_basis_per_kwh",
    "sensor.amber_general_price",
    "sensor.amber_feed_in_price",
    "sensor.brain4_required_profitable_sell_price",
], hours=48)

costs_view = view("Costs", "costs", "mdi:cash-multiple", [
    [title("Costs & profit", icon="mdi:cash-multiple"), costs_basis],
    [costs_economics, costs_today],
    [costs_basis_state],
    [costs_history],
])

# ============================================================
# TAB 6: CONTROLS
# ============================================================
controls_master = entities("Master switches", [
    {"entity": "input_boolean.brain4_cutover_master", "name": "Cutover master"},
    {"entity": "input_boolean.brain4_controller_armed", "name": "Controller armed"},
    {"entity": "input_boolean.brain4_shadow_mode", "name": "Shadow mode"},
    {"entity": "input_boolean.brain4_battery_sell_allowed", "name": "Battery sell allowed"},
    {"entity": "input_boolean.brain4_feed_in_first_validated", "name": "Feed-in First validated"},
    {"entity": "input_boolean.brain4_v2_apply_disabled_confirmed", "name": "v2 apply disabled"},
    {"entity": "input_boolean.brain4_cost_basis_valid", "name": "Cost basis valid"},
    {"entity": "input_boolean.brain4_cost_basis_reanchor_request", "name": "Re-anchor request"},
])

controls_manual = entities("Manual override & power", [
    {"entity": "input_select.brain4_manual_override", "name": "Manual override"},
    {"entity": "input_number.brain4_charge_kw", "name": "Charge kW"},
    {"entity": "input_number.brain4_discharge_kw", "name": "Discharge kW"},
    {"entity": "input_number.brain4_max_grid_draw_kw", "name": "Max grid draw kW"},
    {"entity": "input_number.brain4_min_mode_hold_min", "name": "Min mode hold (min)"},
    {"entity": "input_number.brain4_mode_change_cooldown_min", "name": "Mode-change cooldown (min)"},
    {"entity": "input_number.brain4_min_power_delta_kw", "name": "Min power delta kW"},
    {"entity": "input_number.brain4_min_energy_delta_kwh", "name": "Min energy delta kWh"},
])

controls_prices = entities("Price thresholds", [
    {"entity": "input_number.brain4_buy_limit", "name": "Buy limit"},
    {"entity": "input_number.brain4_aggressive_buy_limit", "name": "Aggressive buy limit"},
    {"entity": "input_number.brain4_sell_hard_limit", "name": "Sell hard limit"},
    {"entity": "input_number.brain4_sell_soft_limit", "name": "Sell soft limit"},
    {"entity": "input_number.brain4_min_profitable_spread", "name": "Min profitable spread"},
    {"entity": "input_number.brain4_min_price_delta", "name": "Min price delta"},
    {"entity": "input_number.brain4_solar_spill_min_export_price", "name": "Spill min export"},
])

controls_battery_model = entities("Battery & bridge model", [
    {"entity": "input_number.brain4_battery_capacity_kwh", "name": "Battery capacity"},
    {"entity": "input_number.brain4_safety_buffer_kwh", "name": "Safety buffer"},
    {"entity": "input_number.brain4_large_load_allowance_kwh", "name": "Large load allowance"},
    {"entity": "input_number.brain4_solar_haircut_pct", "name": "Solar haircut %"},
    {"entity": "input_number.brain4_max_refill_horizon_h", "name": "Max refill horizon"},
    {"entity": "input_number.brain4_round_trip_efficiency", "name": "Round-trip eff"},
    {"entity": "input_number.brain4_battery_friction_aud_per_kwh", "name": "Battery friction"},
    {"entity": "input_number.brain4_hot_water_default_kwh", "name": "Hot water default"},
    {"entity": "input_number.brain4_house_load_default_kw", "name": "House load default"},
])

controls_misc = entities("Other tunables & defaults", [
    {"entity": "input_number.brain4_data_max_age_min", "name": "Data max age (min)"},
    {"entity": "input_number.brain4_forecast_max_age_min", "name": "Forecast max age (min)"},
    {"entity": "input_number.brain4_replacement_lookback_hours", "name": "Replacement lookback (h)"},
    {"entity": "input_number.brain4_replacement_margin", "name": "Replacement margin"},
    {"entity": "input_number.brain4_rank_buy_slots", "name": "Rank buy slots"},
    {"entity": "input_number.brain4_rank_sell_slots", "name": "Rank sell slots"},
    {"entity": "input_number.brain4_trade_target_soc", "name": "Trade target SoC"},
    {"entity": "input_number.brain4_sell_buffer_soc", "name": "Sell buffer SoC"},
    {"entity": "input_number.brain4_solar_spill_soc", "name": "Spill SoC"},
])

controls_actions = {
    "type": "entities",
    "title": "Diagnostic actions",
    "show_header_toggle": False,
    "entities": [
        {
            "type": "call-service",
            "name": "Run nightly CSV export now",
            "icon": "mdi:file-export-outline",
            "service": "shell_command.brain4_export_csv",
            "action_name": "Run",
        },
        {
            "type": "call-service",
            "name": "Reload all YAML",
            "icon": "mdi:reload",
            "service": "homeassistant.reload_all",
            "action_name": "Reload",
        },
    ],
}

controls_view = view("Controls", "controls", "mdi:tune-vertical", [
    [title("Controls â€” switches & tunables", icon="mdi:tune-vertical"), controls_master],
    [controls_manual, controls_prices],
    [controls_battery_model, controls_misc],
    [controls_actions],
])

# ============================================================
# TAB 7: GRID HEALTH (preserved from existing dashboard)
# ============================================================
grid_voltage_now = m_template(
    primary="{{ states('sensor.fox_rvolt') }} V",
    secondary="Live grid voltage (Fox)",
    icon="mdi:transmission-tower",
    icon_color=(
        "{% set v = states('sensor.fox_rvolt')|float(230) %}"
        "{% if v > 253 %}red{% elif v > 250 %}orange{% else %}green{% endif %}"
    ),
    entity="sensor.fox_rvolt",
    tap_more=True,
)

grid_evidence = entities("DNSP voltage evidence", [
    {"entity": "sensor.fox_rvolt", "name": "Voltage now"},
    {"entity": "sensor.brain4_volt_max_24h", "name": "Peak 24h"},
    {"entity": "sensor.brain4_volt_max_7d", "name": "Peak 7d"},
    {"entity": "sensor.brain4_hours_over_253v_7d", "name": "Hours >253V (7d)"},
    {"entity": "sensor.brain4_hours_over_253v_90d", "name": "Hours >253V (90d)"},
    {"entity": "counter.brain4_volt_minutes_above_253", "name": "Minutes >253V today"},
])

grid_state = entities("Grid state", [
    {"entity": "sensor.brain4_grid_lost", "name": "Grid lost?"},
    {"entity": "sensor.brain4_grid_draw_kw", "name": "Grid draw"},
    {"entity": "input_number.brain4_max_grid_draw_kw", "name": "Max grid draw kW"},
    {"entity": "binary_sensor.brain4_grid_health_problem", "name": "Grid health problem?"},
])

grid_history = history("Grid voltage (24h)", [
    "sensor.fox_rvolt",
    "sensor.fox_eps_rvolt",
], hours=24)

grid_view = view("Grid", "grid", "mdi:transmission-tower", [
    [title("Grid health & DNSP evidence", icon="mdi:transmission-tower"), grid_voltage_now],
    [grid_evidence, grid_state],
    [grid_history],
])

# ============================================================
# Assemble dashboard
# ============================================================
dashboard = {
    "version": 1,
    "minor_version": 1,
    "key": "lovelace.dashboard_brain4_shadow",
    "data": {
        "config": {
            "title": "Brain v4",
            "views": [
                overview_view,
                forecasting_view,
                reasoning_view,
                solar_view,
                costs_view,
                controls_view,
                grid_view,
            ],
        }
    },
}

OUT.write_text(json.dumps(dashboard, indent=2))
print(f"Wrote {OUT} ({OUT.stat().st_size} bytes, {len(dashboard['data']['config']['views'])} views)")
