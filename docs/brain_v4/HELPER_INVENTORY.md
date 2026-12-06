# Brain4 Helper Inventory

Canonical reference for every mutable `brain4_*` Home Assistant helper defined
or consumed by the active Brain4 packages. The defining packages are
`brain4_apply.yaml`, `brain4_economics.yaml`, `brain4_shadow.yaml` and
`brain4_insurance_decision_shadow.yaml`; analytical packages consume some of
their outputs but define no additional mutable `brain4_*` helper.

**Last verified configuration:** 2026-09-07 against the active package
definitions; `python3 config/scripts/brain4_documentation_audit.py` passes.
**Configured count:** 64 `brain4_*` helpers (7 `input_boolean` + 4 `input_datetime`
+ 47 `input_number` + 1 `input_select` + 2 `input_text` + 3 `counter`)
plus 1 `sensor.statistics` (`sensor.brain4_import_price_avg`). This count is a
configuration inventory, not a claim that every helper has a particular runtime
state; the 2026-09-07 cooldown counter awaits the next planned Core restart
because this build has no `counter.reload` service. Consult `CURRENT_STATE.md`
for a dated live snapshot.

The active table below is machine-checked by:

```bash
python3 config/scripts/brain4_documentation_audit.py
```

Adding/removing a helper without updating this table makes that command fail.

**Statistical-shadow addendum verified 2026-07-21:** the three entities in
`brain4_statistical_shadows.yaml` are observation sensors, not mutable helpers;
they do not change the helper count above and have no live decision consumer.

**Solar-sufficiency addendum verified 2026-07-22:** the two sensors and archive
automation in `brain4_solar_sufficiency_shadow.yaml` are isolated analytics;
they add no mutable helper and have no live decision or actuator consumer.

**Insurance-decision canary addendum 2026-07-24:**
`sensor.brain4_insurance_decision_shadow` remains a SELECT-only engine surface
with a Recorder-backed same-day latch. Its package now owns three explicit
configuration helpers (enable, price cap and maximum target SoC) and the
fail-closed request binary. It still defines no automation/action/service;
Brain4/apply retain decision and actuation ownership.

**EV-voltage addendum verified 2026-07-24:** five config-flow helpers form an
isolated charger-voltage shadow. They are outside the `brain4_*` count, have no
actuator consumer and report unknown/unavailable when there is no valid active
charge sample.

_2026-06-04 audit: removed dead helper `brain4_buy_limit_hysteresis`
(defined in `brain4_shadow.yaml` but never referenced in any template or
automation)._

---

## Naming rules

1. Every helper used by Brain4 logic is prefixed `brain4_*`.
2. Legacy v2 helpers (`arb_*`, `solar_brain_*`, `arbitrage_*`) are NOT
   referenced by Brain4 code. They remain in HA as inert artefacts of the
   retired v2 controller and may be removed later.
3. Cross-system helpers owned by other packages (EV, Amber) are referenced
   by their canonical names but are NOT renamed (they belong elsewhere).

## Owning packages

| Helper namespace                 | Owning package                  |
| -------------------------------- | ------------------------------- |
| `brain4_*` (apply / safety)      | `config/packages/brain4_apply.yaml`     |
| `brain4_*` (economics layer)     | `config/packages/brain4_economics.yaml` |
| `brain4_cost_basis_*`, `brain4_stored_cost_*`, `brain4_costed_energy_*`, `brain4_last_charge_total_kwh`, `brain4_last_discharge_total_kwh`, `brain4_round_trip_efficiency`, `brain4_min_profitable_spread`, `brain4_replacement_margin`, `brain4_battery_friction_aud_per_kwh`, `brain4_rank_buy_slots`, `brain4_rank_sell_slots`, `brain4_sell_soft_limit`, `brain4_solar_spill_*`, `brain4_data_max_age_min`, `brain4_forecast_max_age_min`, `brain4_sell_buffer_soc` | `brain4_economics.yaml` |
| Decision / Reason / Data Fresh templates | `brain4_shadow.yaml` |
| Mode actuation + safety guardrails | `brain4_apply.yaml` |
| Statistical observation sensors | `brain4_statistical_shadows.yaml` |
| Solar sufficiency / insurance observation sensors | `brain4_solar_sufficiency_shadow.yaml` |
| Insurance decision engine, canary helpers and request binary | `brain4_insurance_decision_shadow.yaml` |
| Unified shadow scorecard | `brain4_shadow_scorecard.yaml` |

---

## Master table

> "Read by" lists the package(s) whose templates / automations consume the
> helper. "Default" is the package `initial:` value. `(restore)` means the
> helper deliberately has no `initial:` and Home Assistant restores its state.

<!-- BEGIN ACTIVE BRAIN4 HELPERS -->

### `input_boolean`

| Entity                                       | Default | Read by                  | Purpose                                               |
| -------------------------------------------- | ------- | ------------------------ | ----------------------------------------------------- |
| `input_boolean.brain4_battery_sell_allowed`  | (restore) | apply, shadow          | Master enable for any sell mode                       |
| `input_boolean.brain4_controller_armed`      | (restore) | apply, shadow          | Hard kill — when off, Decision is `Self Use`          |
| `input_boolean.brain4_cost_basis_valid`      | on      | economics                | Anchor-validity flag for cost-basis tracker           |
| `input_boolean.brain4_cost_basis_reanchor_request` | off | economics              | Operator one-shot flag (#17) — set `on` to force re-anchor on next tick; tracker turns it off after anchoring |
| `input_boolean.brain4_feed_in_first_validated`| (restore) | apply                  | Confirms Feed-In-First was tested before allowing sell|
| `input_boolean.brain4_insurance_canary_enabled`| off   | insurance canary, shadow | Explicit arm for bounded live insurance requests      |
| `input_boolean.brain4_shadow_mode`           | (restore) | apply, shadow          | When on, Decision is calculated but NOT actuated      |

### `input_datetime`

| Entity                                          | Default       | Read by    | Purpose                                                   |
| ----------------------------------------------- | ------------- | ---------- | --------------------------------------------------------- |
| `input_datetime.brain4_last_cost_basis_update`  | (auto-seeded) | economics  | Audit trail of last cost-basis tick                       |
| `input_datetime.brain4_last_mode_change`        | (auto-seeded) | apply      | Cooldown anchor for `brain4_mode_change_cooldown_min`     |
| `input_datetime.brain4_last_action_at`          | (auto-seeded) | apply      | Audit trail — timestamp of last applied mode change (P2)  |
| `input_datetime.brain4_last_restart`            | (auto-seeded) | daily_summary | Stamped on HA start; anchors restart-frequency reporting. Defined in `brain4_daily_summary.yaml` |

### `input_text`

| Entity                                  | Default | Read by | Purpose                                                       |
| --------------------------------------- | ------- | ------- | ------------------------------------------------------------- |
| `input_text.brain4_last_action`         | (empty) | apply   | Audit trail — desired mode of the last applied change (P2)    |
| `input_text.brain4_last_reason`         | (empty) | apply   | Audit trail — truncated `sensor.brain4_reason` at apply time (P2) |

### `counter`

| Entity                                          | Default | Read by | Purpose                                                          |
| ----------------------------------------------- | ------- | ------- | ---------------------------------------------------------------- |
| `counter.brain4_apply_count`                    | 0       | apply   | Count of mode applications since boot/restore                    |
| `counter.brain4_apply_safety_block_count`       | 0       | apply   | Count of Force Charge requests refused or returned by a safety gate |
| `counter.brain4_apply_cooldown_block_count`     | 0       | apply   | Count of routine mode changes skipped by the anti-chatter cooldown |

### `input_select`

| Entity                              | Default     | Options                              | Read by | Purpose                              |
| ----------------------------------- | ----------- | ------------------------------------ | ------- | ------------------------------------ |
| `input_select.brain4_manual_override`| `Auto`     | `Auto / Self Use / Feed In First / Force Charge / Hold` | apply, shadow | Operator manual override             |

### `input_number` — pricing & economics

| Entity                                              | Default | Unit       | Read by         | Purpose                                                           |
| --------------------------------------------------- | ------- | ---------- | --------------- | ----------------------------------------------------------------- |
| `input_number.brain4_buy_limit`                     | 0.20    | $/kWh      | shadow          | Ceiling on eligible buy slots                                     |
| `input_number.brain4_insurance_canary_price_ceiling`| 0.03    | $/kWh      | insurance canary | Independent hard price ceiling for live insurance requests       |
| `input_number.brain4_aggressive_buy_limit`          | 0.06    | $/kWh      | shadow          | Threshold below which a buy is "aggressive" / always-buy          |
| `input_number.brain4_sell_hard_limit`               | 0.35    | $/kWh      | shadow          | Always-sell threshold when SoC permits                            |
| `input_number.brain4_sell_soft_limit`               | 0.15    | $/kWh      | economics, shadow | Floor on eligible sell slots                                    |
| `input_number.brain4_precharge_price_limit`          | 0.10    | $/kWh      | shadow          | Cheap shoulder-price ceiling for overnight gap pre-charge        |
| `input_number.brain4_min_profitable_spread`         | 0.03    | $/kWh      | economics       | Required headroom of sell-now − break-even                        |
| `input_number.brain4_replacement_margin`            | 0.05    | $/kWh      | economics       | Forward-replacement gate margin                                   |
| `input_number.brain4_replacement_horizon_hours`     | (restore; min 1) | h | economics | Hard cap on how far forward replacement prices are searched |
| `input_number.brain4_replacement_refill_window_hours` | (restore; min 1) | h | economics | Physical refill-duration window used for replacement price |
| `input_number.brain4_replacement_lookback_hours`    | 24      | h          | economics       | Window backing `sensor.brain4_import_price_avg` (re-anchor source, A.1.7) |
| `input_number.brain4_min_price_delta`               | 0.01    | $/kWh      | (reserved)      | Anti-chatter (#24): ignore price ticks smaller than this for mode-change purposes |
| `input_number.brain4_anchor_basis_cap`              | 0.08    | $/kWh      | economics       | Caps cost-basis re-anchors so solar-heavy stored energy is not repriced at average import cost |
| `input_number.brain4_battery_friction_aud_per_kwh`  | 0.03    | $/kWh      | economics       | Per-kWh degradation/cycling cost added to break-even              |
| `input_number.brain4_round_trip_efficiency`         | 0.88    | (ratio)    | economics       | RTE used to convert stored cost → effective break-even            |
| `input_number.brain4_costed_energy_kwh`             | 12.283  | kWh        | economics       | Running kWh whose cost basis is tracked                           |
| `input_number.brain4_stored_cost_total`             | 2.08    | $          | economics       | Running $ in stored battery energy                                |
| `input_number.brain4_last_battery_charge_total_kwh`         | 2422.4  | kWh        | economics       | Last seen FoxESS lifetime charge total (delta source) — P3 rename |
| `input_number.brain4_last_battery_discharge_total_kwh`      | 2979.3  | kWh        | economics       | Last seen FoxESS lifetime discharge total (delta source) — P3 rename |
| `input_number.brain4_last_soc_kwh`                  | 0       | kWh        | economics       | Last SoC-derived battery energy used by the cost-basis tracker     |
| `input_number.brain4_solar_spill_min_export_price`  | 0.00    | $/kWh      | economics       | Min export price required to recommend solar spill                |
| `input_number.brain4_solar_haircut_pct`             | 25      | %          | shadow          | Haircut on solar forecast when computing surplus                  |

### `input_number` — sizing, freshness, ranking

| Entity                                          | Default | Unit  | Read by    | Purpose                                                |
| ----------------------------------------------- | ------- | ----- | ---------- | ------------------------------------------------------ |
| `input_number.brain4_battery_capacity_kwh`      | 40.0    | kWh   | apply, economics | Usable battery capacity                          |
| `input_number.brain4_insurance_canary_max_target_soc` | 55 | % | insurance canary | Independent maximum SoC; lower model target wins |
| `input_number.brain4_safety_buffer_kwh`         | 1.5     | kWh   | shadow     | Reserved buffer never traded                           |
| `input_number.brain4_large_load_allowance_kwh`  | 2.0     | kWh   | shadow     | Reserved for forecast large-load events                |
| `input_number.brain4_max_refill_horizon_h`      | 24      | h     | shadow     | Window across which to plan refill                     |
| `input_number.brain4_min_energy_delta_kwh`      | 0.3     | kWh   | shadow     | Hysteresis to avoid micro mode-thrash                  |
| `input_number.brain4_data_max_age_min`          | 15      | min   | shadow     | Fast-source freshness window                           |
| `input_number.brain4_forecast_max_age_min`      | 180     | min   | shadow     | Slow-source freshness window                           |
| `input_number.brain4_rank_buy_slots`            | 6       | count | economics  | Window size for ranked buy slots                       |
| `input_number.brain4_rank_sell_slots`           | 6       | count | economics  | Window size for ranked sell slots                      |
| `input_number.brain4_trade_target_soc`          | 85      | %     | shadow     | Target SoC for trade refill                            |
| `input_number.brain4_sell_buffer_soc`           | 10      | %     | economics  | SoC headroom above floor required to sell              |
| `input_number.brain4_solar_spill_soc`           | 95      | %     | economics  | SoC threshold above which spill is recommended         |

### `input_number` — actuation & safety (apply)

| Entity                                      | Default | Unit   | Read by | Purpose                                                |
| ------------------------------------------- | ------- | ------ | ------- | ------------------------------------------------------ |
| `input_number.brain4_charge_kw`             | 9.9     | kW     | apply   | Requested Force Charge magnitude before grid-cap limiting |
| `input_number.brain4_discharge_kw`          | 9.9     | kW     | apply   | Sell command magnitude                                 |
| `input_number.brain4_max_grid_draw_kw`      | 14.0    | kW     | apply   | Site grid budget; 1 kW margin applied separately       |
| `input_number.brain4_grid_cap_margin_kw`    | 1.0     | kW     | apply   | Safety margin subtracted from grid headroom            |
| `input_number.brain4_min_charge_kw`         | 1.0     | kW     | apply   | Refuse/exit Force Charge when safe headroom is below this |
| `input_number.brain4_min_power_delta_kw`    | 0.2     | kW     | apply   | Min change to issue a new setpoint                     |
| `input_number.brain4_min_mode_hold_min`     | 5       | min    | apply   | Min time in a mode before another switch is allowed    |
| `input_number.brain4_mode_change_cooldown_min`| 5     | min    | apply   | Cooldown after every mode change                       |

### `input_number` — fallbacks & plausibility (P3)

| Entity                                          | Default | Unit  | Read by   | Purpose                                                |
| ----------------------------------------------- | ------- | ----- | --------- | ------------------------------------------------------ |
| `input_number.brain4_hot_water_default_kwh`     | 4.0     | kWh   | (reserved) | Fallback when `sensor.arb_hot_water_forecast_kwh` missing (spec L267) |
| `input_number.brain4_house_load_default_kw`     | 0.6     | kW    | (reserved) | Fallback when rolling load sensor missing (spec L279)  |
| `input_number.brain4_max_charge_delta_kwh`      | 5.0     | kWh   | economics | Plausibility cap on per-tick charge/discharge delta (#18, spec L302) |
| `input_number.brain4_errors_today`              | (no `initial:`) | count | daily_summary | Accumulator of brain4 error-log lines for the day. Carries NO `initial:` deliberately — see §3 of CURRENT_STATE; an accumulator with `initial:` is zeroed on every restart. Defined in `brain4_daily_summary.yaml` |

<!-- END ACTIVE BRAIN4 HELPERS -->

---

## Statistical shadow sensors (not helpers)

| Entity | Produced by | Consumers | Purpose |
|---|---|---|---|
| `sensor.brain4_load_distribution_shadow` | `brain4_load_distribution.py` | presentation shadow only | Upcoming-night whole-site P10/P50/P90 kWh |
| `sensor.brain4_price_likelihood_shadow` | `brain4_price_likelihood.py` | presentation shadow only | 24h cheap-buy/profitable-sell probabilities |
| `sensor.brain4_statistical_outlook_shadow` | package template | none | Compact health/outlook presentation |

These sensors define no `input_*`, counter, automation, action, or write path.
See `docs/brain_v4/statistical-shadow-design.md`.

## Solar sufficiency shadow sensors (not helpers)

| Entity | Produced by | Consumers | Purpose |
|---|---|---|---|
| `sensor.brain4_solar_sufficiency_shadow` | `brain4_solar_sufficiency_shadow.py` | `brain4_insurance_decision_shadow.py` and scorecard, observation only | Calibrated dawn-shortfall probability and full solar/load/battery evidence |
| `sensor.brain4_midday_insurance_shadow` | package template | none | Conservative grid kWh/target SoC and price-aware action label |

`automation.brain4_shadow_archive_solcast_curve_30_min` is an analytical data
collector, not a control automation. Its shell command can only append Solcast
curves to `brain4_solar_forecast_archive`. See
`docs/brain_v4/solar-sufficiency-shadow-design.md`.

## Insurance decision engine and guarded request

| Entity | Produced by | Consumers | Purpose |
|---|---|---|---|
| `sensor.brain4_insurance_decision_shadow` | `brain4_insurance_decision_shadow.py` via `brain4_insurance_decision_shadow.yaml` | canary request and unified scorecard | Persistent/hysteretic exact-ranked plan: charge kWh, target SoC, timing and `would_charge_now` |
| `binary_sensor.brain4_insurance_canary_charge_request` | package template | twin Brain4 decision/reason templates | Fail-closed <=3c, <=55% live request; no direct actuator |

The engine reads Recorder only. Persistence is its prior recorded `latched`
attribute; it does not write Recorder or a helper. Its package defines no
automation/action/service/actuator target. See
`docs/brain_v4/insurance-decision-shadow-design.md`.

## Unified shadow scorecard (not a helper)

| Entity | Produced by | Consumers | Purpose |
|---|---|---|---|
| `sensor.brain4_shadow_scorecard` | `brain4_shadow_scorecard.py` via `brain4_shadow_scorecard.yaml` | none | Combined load/price/solar/insurance-decision/EV/ledger health, calibration depth/quality, EV divergence and work-mode audit |

The package defines no helper, automation, action, service or target. The engine
is Recorder SELECT-only and has no HA token. See
`docs/brain_v4/shadow-scorecard-design.md`.

---

## EV voltage observation helpers (cross-package, no actuator)

| Entity | Helper type | Consumer | Purpose |
|---|---|---|---|
| `sensor.ev_active_charger_voltage_shadow` | template sensor | threshold only | TeslaMate charger voltage gated by add-on liveness, >=5 A actual draw and plausible voltage |
| `sensor.ev_circuit_voltage_drop_shadow` | template sensor | threshold only | Fox grid voltage minus TeslaMate charger voltage during a valid charge |
| `binary_sensor.ev_low_supply_voltage_shadow` | threshold | voltage group only | on below 210 V; 1 V hysteresis |
| `binary_sensor.ev_circuit_voltage_drop_high_shadow` | threshold | voltage group only | on above 10 V downstream drop; 1 V hysteresis |
| `binary_sensor.ev_voltage_sag_shadow` | binary sensor group (`all=false`) | presentation/inspection only | any voltage shadow warning |

The raw MQTT entity `sensor.eva_teslamate_charger_voltage` is not a helper. Its
retained discovery definition and the no-actuation boundary are documented in
`docs/brain_v4/ev-voltage-alert-observability.md`.

---

## Cross-package shared helpers (NOT renamed)

These are owned by other packages and reused by Brain4 by reference.

| Entity                                  | Owner                  | Used for                                        |
| --------------------------------------- | ---------------------- | ----------------------------------------------- |
| `input_boolean.ev_smart_charging_enabled`| EV package            | EV charging coordination gate                   |
| `input_number.arb_ev_expected_kwh_today`| machine compatibility register | One-way copy of canonical EV expected top-up feeding dynamic reserve |
| `binary_sensor.amber_price_spike`       | Amber integration     | Spike-detection trigger                         |
| `sensor.amber_general_price`            | Amber integration     | Live buy price                                  |
| `sensor.amber_feed_in_price`            | Amber integration     | Live sell price                                 |
| `sensor.amber_general_forecast`         | Amber integration     | Buy forecast (slow source)                      |
| `sensor.amber_feed_in_forecast`         | Amber integration     | Sell forecast (slow source)                     |
| `sensor.solcast_pv_forecast_forecast_today` | Solcast           | PV forecast (slow source)                       |
| `sensor.fox_battery_soc`                | FoxESS Modbus         | Live SoC                                        |
| `select.fox_work_mode`                  | FoxESS Modbus         | Mode actuation target                           |
| `sensor.arbitrage_brain_v2_decision` / `..._reason` | retired v2 | Read-only parity reference (no longer drives)   |

---

## Migration history

| Date       | Change                                                                                                                          | Commit   |
| ---------- | ------------------------------------------------------------------------------------------------------------------------------- | -------- |
| 2026-06-04 | Initial economics layer (cost basis, ranked windows, replacement risk, solar spill) deployed and seeded from v2.                 | `43fe24c`|
| 2026-06-04 | Decision / Reason / Data Fresh templates swapped to full B.1 spec.                                                              | `73481b3`|
| 2026-06-04 | Last legacy refs migrated: `arb_buy_aggressive` → `brain4_aggressive_buy_limit`; `battery_friction_aud_per_kwh` → `brain4_battery_friction_aud_per_kwh`. | `d25f356`|
| 2026-06-04 | P1: cost-basis re-anchor flag, `sensor.brain4_import_price_avg` (statistics, 24h), `brain4_min_price_delta` (reserved). | `bc795aa`|
| 2026-06-04 | P2: audit trail (`input_text.brain4_last_action` / `_last_reason`, `input_datetime.brain4_last_action_at`), agreement counters, Forecast Snapshot logger, Agreement Tracker + Daily Reset automations. | `bc45ee3`|
| 2026-06-04 | P3: rename `brain4_last_charge_total_kwh` → `brain4_last_battery_charge_total_kwh` (and discharge) per spec L520/L531; add fallback helpers `brain4_hot_water_default_kwh`, `brain4_house_load_default_kw`, `brain4_max_charge_delta_kwh` (spec L267/L279/L302); cost-basis tracker now uses `brain4_max_charge_delta_kwh` for the plausibility cap. | `4bed104`|
| 2026-06-04 | P4: nightly CSV export (`shell_command.brain4_export_csv`, `automation.brain4_nightly_csv_export`, `/config/scripts/brain4_export_csv.py`); recorder include block for `brain4_*` entities + `commit_interval`/`purge_keep_days`; 4 host-only secrets `brain4_recorder_db_*`. Manual run produced 188-row CSV. | _this commit_ |

---

## Verification

To re-confirm the live inventory:

```bash
# from the HA host
T="<long-lived-token>"
curl -sk -H "Authorization: Bearer $T" "https://localhost:8123/api/states" \
  | python3 -c "
import sys,json
data=json.load(sys.stdin)
b=sorted(s['entity_id'] for s in data
  if s['entity_id'].startswith(('input_number.brain4_','input_boolean.brain4_','input_datetime.brain4_','input_select.brain4_')))
print(len(b)); [print(' ',e) for e in b]"
```

To re-confirm zero legacy refs in code:

```pwsh
# from the workspace root
Select-String -Path config/packages/brain4_*.yaml `
  -Pattern '(arb_|solar_brain_|battery_friction_aud_per_kwh)' `
  | Where-Object { $_.Line -notmatch '^\s*#' }
```

The second command should return nothing.
