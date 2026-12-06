# Brain4 / EV Interface Contract

Canonical map of the running energy controller's functions, inputs, outputs,
authority boundaries and failure behaviour.

**Verified against the active repository configuration and Home Assistant
2026.7.3 on 2026-07-24.**

This document answers a narrower question than `CURRENT_STATE.md`: not merely
what policy Brain4 intends to implement, but exactly what each component reads,
publishes or writes. The generated appendix is exhaustive for entity IDs present
in version-controlled Brain4/EV configuration. Config-flow-only entities are
listed explicitly because they cannot be discovered from YAML alone.

Run this before and after every Brain4/EV change:

```bash
python3 config/scripts/brain4_documentation_audit.py
```

After adding or removing an entity reference:

```bash
python3 config/scripts/brain4_documentation_audit.py --write
python3 config/scripts/brain4_documentation_audit.py
```

`--write` changes only the generated appendix. It does not update the curated
semantics below and does not touch Home Assistant state, helpers or `.storage`.

---

## 1. Authority and data flow

There are three authority levels:

| Level | Meaning | Components |
|---|---|---|
| Live control | May change a physical inverter or vehicle setting | `brain4_apply.yaml`, EV current automation `1778531474733`, EV charge-limit sync in `ev_charge_guard.yaml`, `foxess_export_curtailment.yaml` |
| Guarded decision input | May influence a live decision but owns no actuator | core Brain4 decision, economics layer, insurance canary request |
| Observation/shadow | Publishes evidence only; no live decision or actuator consumer unless explicitly promoted | load, ledger, statistics, solar-sufficiency analytics, scorecard, ranked-sell observer, EV reserve recovery and voltage shadow |

The physical flow is:

```text
Fox / Amber / Solcast / Tesla / policy helpers / Recorder
                         |
                         v
       fused facts, forecasts, economics and shadows
                         |
                         v
      sensor.brain4_decision + sensor.brain4_reason
                         |
                         v
         sensor.brain4_effective_desired_mode
                         |
                         v
       brain4_apply safety, cooldown and grid cap
                         |
                         v
 Fox power setpoints + select.fox_work_mode

EV facts + Brain4 mode/price + EV policy helpers
                         |
                         v
          sensor.ev_shadow_target_amps
                         |
                         v
       sensor.ev_effective_charge_current
                         |
                         v
  automation 1778531474733 -> number.eva_charge_current
```

No shadow may be assumed harmless merely because its filename contains
`shadow`: consumer direction determines authority. Conversely,
`brain4_shadow.yaml` is the live core decision package despite its historical
filename.

---

## 2. Function inventory

| Owner | Function and cadence | Principal inputs | Published result | Authority / failure behaviour |
|---|---|---|---|---|
| `brain4_shadow.yaml` | Core battery decision, bridge/overnight requirements, reserve floors, source freshness and human-readable reason; template-reactive | Fox SoC/power/floor, Amber prices/forecasts, Solcast, house load, EV fused demand, economics outputs, policy helpers | `sensor.brain4_decision`, `sensor.brain4_reason`, bridge/overnight/reserve/freshness sensors | Live decision input. Invalid operational data selects `Self Use`; manual and arm gates take precedence |
| `brain4_economics.yaml` | Stored-energy cost basis, profitable sell bar, replacement risk, ranked windows and solar-spill economics; templates plus periodic cost-basis maintenance | corrected/raw Fox counters, SoC anchor, Amber prices/forecasts, economic helpers | cost-basis, break-even, replacement, ranked-window, dynamic-floor and spill sensors; mutable accounting helpers | Live decision input. Invalid anchors clear `brain4_cost_basis_valid`; selling then fails closed |
| `brain4_apply.yaml` | Converts desired mode into a safe physical command; state-driven with periodic/startup guards | desired/current mode, armed/shadow/Hold gates, data freshness, Fox charge/discharge/grid measurements, charge/discharge and grid-cap helpers | Fox charge/discharge setpoints, work mode, audit helpers/counters, events and notifications | Sole inverter-mode writer. Refuses unsafe Force Charge; stale data may perform one return to `Self Use`; Hold never writes |
| `brain4_load_shadow.yaml` + `brain4_load_profile.py` | Recorder-derived EV-subtracted overnight house-load profile | Recorder load/EV statistics, night window and sun timing | shadow overnight load/requirement/gap sensors | **Promoted live input:** when `ev_subtracted == true`, `brain4_overnight_required_kwh` uses the load sensor; unavailable/invalid data falls back to the prior proven formula. The adjacent analytical views remain observation-only. |
| `brain4_ledger.yaml` + `brain4_ledger.py` | Tranche/parcel stored-energy ledger | battery energy, charge/discharge totals, prices, work mode and economic assumptions | ledger summary/age sensors and JSON state/summary files | Shadow only. Missing/stale summary fails unavailable; corrupt state is preserved for diagnosis |
| `brain4_statistical_shadows.yaml` + load/price engines | Historical load distribution and price likelihood | Recorder history, upcoming night window, current sell economics | load P10/P50/P90, cheap-buy/profitable-sell probabilities and combined status | Observation only; insufficient history reports building/degraded |
| `brain4_solar_sufficiency_shadow.yaml` + solar/archive engines | Calibrated remaining-solar sufficiency and midday insurance requirement | Solcast file, Recorder load/solar history, battery state, ranked price window | solar-sufficiency and midday-insurance sensors; solar archive evidence | Analytical source. It reaches live control only through the separately armed insurance canary |
| `brain4_insurance_decision_shadow.yaml` + engine | Persistent/hysteretic, exact-ranked insurance charge plan | solar-insurance source, exact ranked-buy state, battery energy/SoC and independent canary caps | `sensor.brain4_insurance_decision_shadow`, `binary_sensor.brain4_insurance_canary_charge_request` | Guarded live input, not an actuator. Any invalid freshness, rank, cap or latch condition fails closed |
| `brain4_ranked_shadow.yaml` + ranked engine | Stateful exact buy/sell slot ranking | Amber forecast attributes, ranking helpers and persisted state | ranked shadow sensor and in-buy/in-sell binaries | Exact buy freshness feeds insurance canary; sell remains advisory. Bootstrap/corruption fails closed |
| `brain4_shadow_scorecard.yaml` + engine | Unified maturity, calibration, divergence and work-mode audit | all analytical shadows plus Recorder history | `sensor.brain4_shadow_scorecard` | Observation only |
| `ev_charge_guard.yaml` | Fused Fleet/TeslaMate facts, target SoC, expected top-up, compatibility output and opportunistic car charge-limit sync | Fleet and TeslaMate state, TeslaMate health, range/reserve/trip/laundry policy and current charge limit | fused EV sensors, target/top-up sensors, `number.eva_charge_limit` writes and logbook evidence | Fused signals fail unknown rather than guess. Charge-limit sync never wakes the car and yields to trip mode |
| `ev_modulation_shadow.yaml` | Promoted EV amperage law despite historical filename | EV fused SoC/plug/location, current runtime maximum, laundry state, Amber price, Fox work mode/SoC, solar surplus and EV policy helpers | `sensor.ev_shadow_target_amps` and comparison sensor | Live decision input. Disabled, invalid, unplugged, target-reached or unsafe laundry state yields 0 A |
| `automations.yaml` ID `1778531474733` | Applies EV amperage target on relevant state changes and `/5` backstop | effective target, fused plug, TeslaMate health, requested and measured current | `number.eva_charge_current`, EV audit helpers, logbook/system log | Sole EV-current writer. Requires plugged plus TeslaMate alive; clamps to the commissioned software ceiling |
| `ev_reserve_recovery_shadow.yaml` + engine | Persistent ranked recovery from 35% toward 50% | EV fused facts, ranked prices, policy settings and Recorder-backed state | EV recovery shadow status/plan | Observation only until its promotion gate passes |
| Config-flow EV voltage helpers | Active-charge voltage and Fox-to-car drop observation | retained TeslaMate voltage, TeslaMate health, actual current and Fox voltage | active voltage, voltage-drop and three warning binaries | Observation only. Idle/invalid is unknown/unavailable; no automatic derate or stop |
| `fox_corrected_counters.yaml` | Removes measured inverter phantom bias from battery energy accounting | `sensor.fox_invbatpower`, persisted counter helpers and phantom-power setting | corrected lifetime/today counters and bias sensor | Accounting input. Zero/deadband samples are skipped; accumulators intentionally omit `initial:` |
| `foxess_export_curtailment.yaml` | Independent negative-export-price PV curtailment | Amber feed-in price, enable/threshold/hysteresis and export-limit readback | `number.fox_export_power_limit`, status and system log | Adjacent live controller, orthogonal to work mode. Invalid price or disabled guard restores the normal limit |

Detailed formulas and promotion evidence remain in the component design
documents. This table is the authoritative ownership/topology index.

---

## 3. Input contracts

### 3.1 External telemetry and forecasts

| Source | Input contract | Principal consumers | Invalid/stale direction |
|---|---|---|---|
| Amber | current general/feed-in prices, price-spike binary and forecast attributes; AUD/kWh | core decision, economics, ranked engines, EV modulation and export curtailment | Blocks price-dependent buys/sells; export guard restores normal export limit |
| FoxESS battery/inverter | SoC, remaining/capacity energy, battery charge/discharge power and totals, inverter battery power, grid/load/PV power, grid voltage, work mode, minimum grid SoC and setpoint readbacks | almost every battery function; EV source verification | Operational staleness permits only safe return to `Self Use`; invalid charge-cap inputs refuse Force Charge |
| Solcast + sun/weather | remaining-today/hour/tomorrow forecasts, next rise/set and archived forecast curve | bridge, overnight horizon, solar sufficiency and weather snapshots | Relevance-aware freshness: Solcast today is required before dawn/daylight and ignored after sunset |
| Tesla Fleet | location, cable/plug, battery level, charge-limit and requested-current controls | fused EV facts, location gate, EV writer and charge-limit sync | Fleet wins while valid/fresh; otherwise TeslaMate fallback is considered |
| TeslaMate/MQTT | retained battery/plug/state, charging state, actual current/power/voltage and service health | fused EV facts, current writer verification and voltage shadow | Retained values are trusted only while TeslaMate is alive; invalid data fails unknown/0 A |
| Laundry circuit | `Idle`, `Active`, `Heavy` or invalid | every positive EV amperage branch | Idle allows normal ceiling; Active derates; Heavy/invalid yields 0 A |
| Recorder/MariaDB | historical state/statistics/event data | load, ledger replay, price likelihood, solar calibration, insurance persistence, scorecard and CSV export | SELECT-only analytics report degraded/invalid; they do not fabricate healthy evidence |
| Local files | Solcast source plus Brain4-owned JSON state/summary files | solar archive/sufficiency, ledger and exact-ranked engine | State writers use atomic replacement; corrupt/stale files fail visibly and are preserved where specified |

### 3.2 Policy and mutable state

Every mutable `brain4_*` helper, its owner, purpose and default is listed in
`HELPER_INVENTORY.md`. Cross-system EV and Fox helpers remain owned by their
respective packages and are listed in that document's cross-package section.

Important distinctions:

- configuration helpers are operator policy;
- accounting helpers are machine-written persistent state;
- audit helpers are outputs, not policy inputs;
- a Home Assistant entity attribute such as
  `state_attr('number.eva_charge_current', 'max')` is runtime hardware/API
  capability evidence, not a substitute for the Brain's policy ceiling;
- configuration-flow helpers are valid Home Assistant configuration, but their
  entity IDs and formulas must be documented because `.storage` is not Git
  source.

### 3.3 Units and signs

| Quantity | Contract |
|---|---|
| Amber price | AUD/kWh; negative feed-in means exporting costs money |
| Brain/Fox power helpers | kW unless the entity explicitly ends in `_w` |
| EV current | A; `0 A` is the commanded pause state |
| SoC | percent |
| `sensor.fox_invbatpower` | positive means battery discharge; carries the documented phantom bias |
| Grid import/export | separate positive kW entities; never infer direction from an undocumented sign |
| Time | Home Assistant timestamps are timezone-aware; Recorder server time is AEST for the documented SQL workflow |

---

## 4. Output and side-effect contracts

### 4.1 Physical outputs

| Output | Sole owner | Meaning and guard |
|---|---|---|
| `number.fox_force_charge_power` | `brain4_apply.yaml` | Battery charge setpoint written before entering Force Charge; capped by site baseline, 14 kW grid budget and margin |
| `number.fox_force_discharge_power` | `brain4_apply.yaml` | Battery discharge/sell setpoint written before entering Force Discharge |
| `select.fox_work_mode` | `brain4_apply.yaml` | Physical inverter mode. No other automation/package may write it |
| `number.eva_charge_current` | automation `1778531474733` | Tesla requested current. Plug and TeslaMate-health gated; policy target is clamped before write |
| `number.eva_charge_limit` | `ev_charge_guard.yaml` | Opportunistically aligns the car's SoC limit to Brain4 target; never wakes the car and does not run in trip mode |
| `number.fox_export_power_limit` | `foxess_export_curtailment.yaml` | Independent export clamp; restored to configured normal on uncertainty |

`brain4_documentation_audit.py` fails if any of these entities gains a different
writer or loses its expected writer.

### 4.2 Home Assistant state outputs

- Decision and explanation sensors: Brain4 decision/reason, effective desired
  mode, write gate, bridge/overnight requirements, reserve floors and freshness.
- Economic sensors: cost basis, effective break-even, replacement price/risk,
  ranked windows and solar-spill recommendation.
- Shadow/analytics sensors: load profile/distribution, price likelihood, solar
  sufficiency/insurance, exact ranking, ledger, scorecard and EV recovery.
- EV facts and decisions: fused plug/SoC, smart target, expected top-up,
  amperage target/effective target and voltage-shadow entities.
- Mutable accounting/audit outputs: Brain4 and EV counters, last action/reason,
  timestamps, stored cost/energy and corrected Fox accumulator helpers.

The generated appendix below is the exact entity-reference surface. A produced
sensor that is not yet consumed can still be a documented output in the function
table and its component design document.

### 4.3 Events, notifications and logs

| Output | Producer | Consumer/purpose |
|---|---|---|
| `brain4_decision_log` event | `brain4_apply.yaml` | Recorder audit, forensic replay and nightly CSV |
| `brain4_forecast_snapshot` event | `brain4_apply.yaml` | Recorder forecast calibration evidence |
| Mobile grid-loss/restoration notifications | `brain4_apply.yaml` | Operator safety alert |
| Home Assistant logbook/system log | EV writer, EV charge-limit sync, solar archive and export curtailment | Operational trace without creating another actuator |

### 4.4 Persistent files

| Path on HA host | Owner | Contract |
|---|---|---|
| `/config/brain4_ledger.json` | `brain4_ledger.py` | Atomic shadow ledger state |
| `/config/brain4_ledger_summary.json` | `brain4_ledger.py` | Command-line sensor summary; staleness checked |
| `/config/brain4_ranked_state.json` | `brain4_ranked_engine.py` | Atomic exact-ranking state; corrupt file set aside |
| `/config/brain4_logs/brain4_YYYY-MM-DD.csv` | `brain4_export_csv.py` | Nightly decision-event export with retention |
| Solar forecast archive storage described in `solar-sufficiency-shadow-design.md` | solar archive engine | Calibration evidence, not a control command |
| Recorder database | Home Assistant | Sensor, event and persistence evidence used read-only by analytical engines |

---

## 5. Configuration-flow-only EV voltage surface

These are part of the running interface even though they are not defined in a
YAML package:

- `sensor.eva_teslamate_charger_voltage` — retained MQTT source;
- `sensor.ev_active_charger_voltage_shadow` — voltage valid only while charging;
- `sensor.ev_circuit_voltage_drop_shadow` — Fox grid voltage minus charger voltage;
- `binary_sensor.ev_low_supply_voltage_shadow` — charger-voltage warning;
- `binary_sensor.ev_circuit_voltage_drop_high_shadow` — cable/circuit-drop warning;
- `binary_sensor.ev_voltage_sag_shadow` — combined investigation flag.

They have no actuator, Brain4-decision or EV-current consumer. Manage them only
through Home Assistant's config-entry APIs/UI, never by editing `.storage`
directly. Their detailed thresholds and alert-source feasibility are in
`ev-voltage-alert-observability.md`.

---

## 6. Change-control contract

A Brain4/EV change is incomplete until all of the following are true:

1. Search all YAML, scripts, dashboards, config entries and external consumers
   for each changed entity or output.
2. Update the curated function/input/output tables in this document.
3. Update `HELPER_INVENTORY.md` for any helper definition, ownership, default,
   range or machine/operator role change.
4. Run `brain4_documentation_audit.py --write`, review the generated entity
   delta, then run it without `--write`.
5. Verify the live entity registry and physical writer set after reload.
6. Keep `docs/` and `config/docs/` byte-identical for every file enforced by the
   audit.
7. Record the change, validation, live state and rollback path in a session log.

The audit is a floor, not a substitute for semantic review. It proves that
known IDs and writers are accounted for; it cannot decide whether a formula,
fallback or safety direction is correct.

---

## 7. Exact entity-reference appendix

<!-- BEGIN GENERATED ENTITY REFERENCES -->

_Generated by `config/scripts/brain4_documentation_audit.py --write`.
This is the exact entity-ID surface referenced by the active packages,
supporting engines, selected EV automations, and documented config-flow
voltage observers. Classification and failure semantics remain in the
curated tables above._

### `automation` (1)

- `automation.ev_smart_apply_recommended_charge_current`

### `binary_sensor` (11)

- `binary_sensor.amber_price_spike`
- `binary_sensor.brain4_insurance_canary_charge_request`
- `binary_sensor.brain4_ranked_shadow_in_buy`
- `binary_sensor.ev_circuit_voltage_drop_high_shadow`
- `binary_sensor.ev_drawing_power`
- `binary_sensor.ev_low_supply_voltage_shadow`
- `binary_sensor.ev_plugged_fused`
- `binary_sensor.ev_voltage_sag_shadow`
- `binary_sensor.eva_charge_cable`
- `binary_sensor.eva_teslamate_plugged_in`
- `binary_sensor.teslamate_running`

### `counter` (4)

- `counter.brain4_apply_cooldown_block_count`
- `counter.brain4_apply_count`
- `counter.brain4_apply_safety_block_count`
- `counter.ev_smart_apply_count`

### `device_tracker` (1)

- `device_tracker.eva_location`

### `input_boolean` (11)

- `input_boolean.brain4_battery_sell_allowed`
- `input_boolean.brain4_controller_armed`
- `input_boolean.brain4_cost_basis_reanchor_request`
- `input_boolean.brain4_cost_basis_valid`
- `input_boolean.brain4_feed_in_first_validated`
- `input_boolean.brain4_insurance_canary_enabled`
- `input_boolean.brain4_shadow_mode`
- `input_boolean.ev_calendar_trip_detected`
- `input_boolean.ev_smart_charging_enabled`
- `input_boolean.ev_trip_mode`
- `input_boolean.foxess_export_curtail_enabled`

### `input_datetime` (5)

- `input_datetime.brain4_last_action_at`
- `input_datetime.brain4_last_cost_basis_update`
- `input_datetime.brain4_last_mode_change`
- `input_datetime.ev_calendar_trip_start`
- `input_datetime.ev_smart_last_action_at`

### `input_number` (64)

- `input_number.arb_ev_expected_kwh_today`
- `input_number.arbitrage_brain_solar_headroom_buffer`
- `input_number.brain4_aggressive_buy_limit`
- `input_number.brain4_anchor_basis_cap`
- `input_number.brain4_battery_capacity_kwh`
- `input_number.brain4_battery_friction_aud_per_kwh`
- `input_number.brain4_buy_limit`
- `input_number.brain4_charge_kw`
- `input_number.brain4_costed_energy_kwh`
- `input_number.brain4_data_max_age_min`
- `input_number.brain4_discharge_kw`
- `input_number.brain4_forecast_max_age_min`
- `input_number.brain4_grid_cap_margin_kw`
- `input_number.brain4_insurance_canary_max_target_soc`
- `input_number.brain4_insurance_canary_price_ceiling`
- `input_number.brain4_large_load_allowance_kwh`
- `input_number.brain4_last_battery_charge_total_kwh`
- `input_number.brain4_last_battery_discharge_total_kwh`
- `input_number.brain4_last_soc_kwh`
- `input_number.brain4_max_charge_delta_kwh`
- `input_number.brain4_max_grid_draw_kw`
- `input_number.brain4_max_refill_horizon_h`
- `input_number.brain4_min_charge_kw`
- `input_number.brain4_min_energy_delta_kwh`
- `input_number.brain4_min_mode_hold_min`
- `input_number.brain4_min_power_delta_kw`
- `input_number.brain4_min_profitable_spread`
- `input_number.brain4_mode_change_cooldown_min`
- `input_number.brain4_precharge_price_limit`
- `input_number.brain4_rank_buy_slots`
- `input_number.brain4_rank_sell_slots`
- `input_number.brain4_replacement_horizon_hours`
- `input_number.brain4_replacement_margin`
- `input_number.brain4_replacement_refill_window_hours`
- `input_number.brain4_round_trip_efficiency`
- `input_number.brain4_safety_buffer_kwh`
- `input_number.brain4_sell_buffer_soc`
- `input_number.brain4_sell_hard_limit`
- `input_number.brain4_sell_soft_limit`
- `input_number.brain4_solar_haircut_pct`
- `input_number.brain4_solar_spill_min_export_price`
- `input_number.brain4_solar_spill_soc`
- `input_number.brain4_stored_cost_total`
- `input_number.brain4_trade_target_soc`
- `input_number.ev_amp_change_dwell_s`
- `input_number.ev_battery_capacity_estimate`
- `input_number.ev_cheap_charge_price`
- `input_number.ev_energy_per_km_estimate`
- `input_number.ev_hard_minimum_soc`
- `input_number.ev_low_charge_current`
- `input_number.ev_min_amps`
- `input_number.ev_minimum_reserve_soc`
- `input_number.ev_normal_target_soc`
- `input_number.ev_peak_defer_price`
- `input_number.ev_volts_per_amp`
- `input_number.ev_weekly_km_safety_buffer`
- `input_number.fox_corrected_charge_day_start_kwh`
- `input_number.fox_corrected_charge_total_kwh`
- `input_number.fox_corrected_discharge_day_start_kwh`
- `input_number.fox_corrected_discharge_total_kwh`
- `input_number.fox_phantom_discharge_kw`
- `input_number.foxess_curtail_hysteresis`
- `input_number.foxess_curtail_price_threshold`
- `input_number.foxess_export_limit_normal_w`

### `input_select` (1)

- `input_select.brain4_manual_override`

### `input_text` (3)

- `input_text.brain4_last_action`
- `input_text.brain4_last_reason`
- `input_text.ev_smart_last_action`

### `number` (6)

- `number.eva_charge_current`
- `number.eva_charge_limit`
- `number.fox_export_power_limit`
- `number.fox_force_charge_power`
- `number.fox_force_discharge_power`
- `number.fox_min_soc_on_grid`

### `select` (1)

- `select.fox_work_mode`

### `sensor` (114)

- `sensor.amber_feed_in_forecast`
- `sensor.amber_feed_in_price`
- `sensor.amber_general_forecast`
- `sensor.amber_general_price`
- `sensor.arb_ev_forecast_kwh`
- `sensor.arb_hot_water_forecast_kwh`
- `sensor.arb_solar_pressure_kwh`
- `sensor.brain4_bridge_available_kwh`
- `sensor.brain4_bridge_gap_kwh`
- `sensor.brain4_bridge_required_kwh`
- `sensor.brain4_bridge_status`
- `sensor.brain4_conservative_solar_until_refill_kwh`
- `sensor.brain4_cost_basis_per_kwh`
- `sensor.brain4_data_fresh`
- `sensor.brain4_decision`
- `sensor.brain4_dynamic_floor_soc`
- `sensor.brain4_dynamic_reserve_floor_kwh`
- `sensor.brain4_effective_desired_mode`
- `sensor.brain4_effective_sell_break_even`
- `sensor.brain4_expected_replacement_price`
- `sensor.brain4_expected_replacement_price_shadow`
- `sensor.brain4_export_price`
- `sensor.brain4_fast_soc_kwh`
- `sensor.brain4_fast_soc_pct`
- `sensor.brain4_forecast_data_fresh`
- `sensor.brain4_grid_draw_kw`
- `sensor.brain4_grid_lost`
- `sensor.brain4_hours_until_dawn`
- `sensor.brain4_hours_until_refill`
- `sensor.brain4_house_load_mean_1h`
- `sensor.brain4_house_load_rolling_kw`
- `sensor.brain4_import_price`
- `sensor.brain4_import_price_avg`
- `sensor.brain4_insurance_decision_shadow`
- `sensor.brain4_ledger`
- `sensor.brain4_ledger_age`
- `sensor.brain4_load_distribution_shadow`
- `sensor.brain4_night_window_hours`
- `sensor.brain4_night_window_offset_h`
- `sensor.brain4_overnight_available_kwh`
- `sensor.brain4_overnight_gap_kwh`
- `sensor.brain4_overnight_required_kwh`
- `sensor.brain4_price_likelihood_shadow`
- `sensor.brain4_ranked_buy_window`
- `sensor.brain4_ranked_sell_window`
- `sensor.brain4_ranked_shadow`
- `sensor.brain4_reason`
- `sensor.brain4_replacement_risk_acceptable`
- `sensor.brain4_required_profitable_sell_price`
- `sensor.brain4_sell_floor_soc`
- `sensor.brain4_sell_floor_soc_shadow`
- `sensor.brain4_shadow_overnight_house_only_kwh`
- `sensor.brain4_shadow_overnight_load`
- `sensor.brain4_shadow_overnight_required_kwh`
- `sensor.brain4_soc_anchor_fresh`
- `sensor.brain4_solar_spill_recommended`
- `sensor.brain4_solar_sufficiency_shadow`
- `sensor.brain4_solar_surplus_power_kw`
- `sensor.brain4_today_remaining_solar_kwh`
- `sensor.brain4_usable_battery_kwh`
- `sensor.electricity_price_avg_7_days`
- `sensor.ev_active_charger_voltage_shadow`
- `sensor.ev_charge_limit_effective`
- `sensor.ev_charge_recommendation`
- `sensor.ev_circuit_voltage_drop_shadow`
- `sensor.ev_effective_charge_current`
- `sensor.ev_laundry_circuit_status`
- `sensor.ev_reserve_recovery_shadow`
- `sensor.ev_shadow_divergence_a`
- `sensor.ev_shadow_solar_surplus_kw`
- `sensor.ev_shadow_target_amps`
- `sensor.ev_smart_expected_topup_kwh`
- `sensor.ev_smart_target_soc`
- `sensor.ev_soc_fused`
- `sensor.eva_battery_level`
- `sensor.eva_battery_range`
- `sensor.eva_charger_power`
- `sensor.eva_teslamate_battery_level`
- `sensor.eva_teslamate_charge_limit_soc`
- `sensor.eva_teslamate_charger_actual_current`
- `sensor.eva_teslamate_charger_power`
- `sensor.eva_teslamate_charger_voltage`
- `sensor.eva_teslamate_charging_state`
- `sensor.eva_teslamate_est_battery_range_km`
- `sensor.eva_teslamate_state`
- `sensor.fox_battery_charge`
- `sensor.fox_battery_charge_total`
- `sensor.fox_battery_discharge`
- `sensor.fox_battery_discharge_total`
- `sensor.fox_battery_soc`
- `sensor.fox_bms_kwh_remaining`
- `sensor.fox_eps_rvolt`
- `sensor.fox_export_power_limit`
- `sensor.fox_grid_consumption`
- `sensor.fox_home_load_power`
- `sensor.fox_invbatpower`
- `sensor.fox_load_power`
- `sensor.fox_pv1_power`
- `sensor.fox_pv2_power`
- `sensor.fox_pv3_power`
- `sensor.fox_pv4_power`
- `sensor.fox_rvolt`
- `sensor.fox_solar_energy_today`
- `sensor.garage_ceilinglight_power`
- `sensor.grid_export_power_kw`
- `sensor.grid_import_power_kw`
- `sensor.house_energy_night`
- `sensor.house_overnight_energy_avg_7d_clamped`
- `sensor.pv_power_fox`
- `sensor.solcast_pv_forecast_forecast_next_hour`
- `sensor.solcast_pv_forecast_forecast_remaining_today`
- `sensor.solcast_pv_forecast_forecast_this_hour`
- `sensor.solcast_pv_forecast_forecast_today`
- `sensor.solcast_pv_forecast_forecast_tomorrow`

### `sun` (1)

- `sun.sun`

### `switch` (1)

- `switch.eva_charge`

**Total exact entity IDs: 224.**

<!-- END GENERATED ENTITY REFERENCES -->
