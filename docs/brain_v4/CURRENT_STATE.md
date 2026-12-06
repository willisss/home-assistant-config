# Brain4 Current State

Canonical current-state reference for the energy/arbitrage system.
**Operational posture refreshed from the live host: 2026-09-07 20:01 AEST.**
Brain4 was armed, live-actuating in `Self Use`, operational data fresh and
manual override `Auto`. Battery SoC was about 66%, bridge status was `SURPLUS`
by 18.18 kWh, and the active overnight-load source was
`shadow_decontaminated`. All eight scorecard components were healthy; the
ledger age was 4.7 minutes. The live EV-current ceiling tracked the charger
maximum and read 32 A. This is a point-in-time operational snapshot, not a
policy change or a substitute for source-timestamp checks.

> **⚠️ This document contains both operational contract and dated forensic
> evidence.** The snapshot above and `docs/START_HERE.md` are the current
> posture. Historical sections retain their original dates and explain why a
> safeguard exists; they do not override a later live verification. See
> `docs/brain_v4/HISTORICAL_INDEX.md` before treating a design/review as active.

If this doc and the live host disagree, the host wins — re-sync with
`scripts/sync-ha-down.sh` and fix this file.

---

## 1. Posture (baseline; live gates refreshed 2026-09-07)

Brain4 is **live-actuating** and is the sole controller:

| Entity | State | Meaning |
|---|---|---|
| `input_boolean.brain4_controller_armed` | `on` | Brain4 may write the inverter |
| `input_boolean.brain4_shadow_mode` | `off` | Not shadow — it actuates |
| `sensor.brain4_data_fresh` | `True` | Operational data is current |
| `input_select.brain4_manual_override` | `Auto` | No manual hold |

**Brain4 is the only automation in the entire config that writes
`select.fox_work_mode`** — not merely the only *active* one. As of 2026-07-17 the
v2 and v1 controllers are deleted, not just disabled; verify with
`grep -c fox_work_mode automations.yaml` = 0.

**Re-audited 2026-07-22 after an unexplained mode excursion.** Recorder context
proved the 14:36 `Self Use -> Force Charge` was written by the legacy UI-created
`Force Buy when price <$0.10` automation when buy price fell to 3c. A second,
disabled force-sell automation contained the same bypass pattern. Both YAML
automations were removed, and the active-config positive-control grep now finds
only `brain4_apply.yaml` as a writer. Their registry entities may show
`unavailable`/`restored` until a future restart; they have no loaded automation
platform and cannot execute. Do not edit `.storage` merely to hide those ghosts.

The separate 11:06:26 `Self Use -> Back-up -> Self Use` interval lasted 30
seconds, had no service-call/automation context, began six seconds after a valid
Brain4 Force Charge exit, and reverted on the next Modbus poll. Treat it as an
inverter/integration readback transient unless it recurs. Seven other non-Self-
Use starts that day had matching Brain4 audit timestamps. No decision threshold
was changed from this forensic pass.

**Re-audited 2026-09-07.** The 12:03:39 `Back-up` readback on 1 September
again had no service context and reverted after 30 seconds. The 15:54:22
`Back-up` row on 5 September lasted 70 ms and shared the exact Brain4 context
and parent context of the immediately following valid `Feed-in First` service
call. Both are integration readback artefacts, not a second writer. The
positive-control configuration grep still identifies `brain4_apply.yaml` as
the only work-mode writer.

The apply configuration now distinguishes safety interventions from normal
anti-chatter: the existing safety counter records refused/returned Force Charge
requests, while `counter.brain4_apply_cooldown_block_count` is configured for
routine cooldown skips. This Home Assistant build exposes no `counter.reload`
service, so the new counter will appear at the next planned Core restart; no
restart was performed for this observability-only change. The existing safety
counter read 1539 at deployment and includes historical cooldown increments;
interpret its safety-only trend from that baseline forward.

The two hard write gates in `brain4_apply.yaml` are:

```
armed AND not shadow
```

`Hold` is the first action branch and stops with no write. Operational staleness
is deliberately not a hard condition: when data becomes stale, the automation
must be able to write one safety return from any non-Self-Use mode to `Self Use`.
After that it is a no-op. Disarming or shadow mode suppresses every write and can
therefore freeze an already-active force mode; select/verify `Self Use` before
using either as a maintenance gate. The normal maintenance sequence is verified
`Self Use` → `Hold`.

### 1.1 Grid-cap apply safety (live 2026-07-23)

Force Charge power now uses the battery-aware site baseline:

```
site_base_kw = grid_import_kw + battery_discharge_kw - battery_charge_kw
headroom_kw  = max_grid_draw_kw - site_base_kw - grid_cap_margin_kw
```

The setpoint is `min(brain4_charge_kw, max(0, headroom_kw))`. Force Charge entry
is refused—and an active Force Charge is returned to `Self Use`—if any cap input
is non-numeric/unavailable or headroom is below `brain4_min_charge_kw`. Both
`input_number.brain4_grid_cap_margin_kw` and
`input_number.brain4_min_charge_kw` are live at 1.0 kW. Safety returns bypass the
mode cooldown; `Hold` still wins and never writes.

The site-budget helper was commissioned at 14.0 kW on 2026-07-24 after
switchboard photographs confirmed a single-phase Hager C63 main grid-supply
breaker and the Fox KH9.9 nameplate confirmed the Australian 63 A / 14.5 kVA AC
input rating. With the separate 1.0 kW margin, normal apply calculations target
no more than about 13.0 kW. This remains a software coordination limit rather
than a hard electrical cutoff; the 63 A breaker and inverter protections remain
the physical limits.

Recorder replay at 17:29–17:35 AEST, while the Tesla drew 3 kW from the battery,
showed corrected limits of about 5.16–5.36 kW; the previous formula returned
9.9 kW throughout. The first post-reload live trace at 17:43 rendered
`cap_inputs_valid=true`, `site_base_load_kw=3.737`,
`charge_grid_headroom_kw=5.263`, `capped_charge_kw=5.3`, and made no write because
requested/applied/current mode were all `Self Use`. Refused-entry and
stale-mid-charge paths were scenario-rendered before deployment. No positive
Force Charge test was manufactured; observe the next natural charge session.

Apply events preserve `requested_desired_mode` and `applied_desired_mode` and
include cap validity, baseline, margin, minimum, headroom and hazard fields.
`sensor.brain4_write_gate_open` now reports armed/not-shadow/not-Hold; attributes
distinguish normal changes from stale-data `safety_return_only`.

## 2. Where the logic lives

All live control and YAML-defined analytical logic is in **version-controlled
packages** on the live host (`/config/packages/`, synced to `config/packages/`
in this repo). The only current exception is the explicitly documented,
read-only EV voltage chain created through Home Assistant config flows; it has
no control consumer and is inventoried in `BRAIN4_INTERFACE.md`.

| Package | Role |
|---|---|
| `brain4_shadow.yaml` | Core decision engine — helpers, bridge/gap model, `Brain4 Decision` / `Brain4 Reason`. (The filename is a historical misnomer; it is **not** shadow-only.) |
| `brain4_economics.yaml` | Cost basis, ranked buy/sell windows, profitability + replacement-risk sensors |
| `brain4_apply.yaml` | `Brain4 Effective Desired Mode` + the automation that writes `select.fox_work_mode` |
| `brain4_load_shadow.yaml` | Recorder-derived, EV-subtracted overnight house-load profile and parallel requirement/gap model |
| `brain4_ledger.yaml` | **Brain4.1 tranche cost-basis — SHADOW only**, computes in parallel, feeds no decision |
| `brain4_statistical_shadows.yaml` | **Load distribution + price likelihood — SHADOW only**, SELECT-only analytics, read by isolated analytical shadows/scorecard but no live decision |
| `brain4_solar_sufficiency_shadow.yaml` | **Solar shortfall risk source**, analytical/SELECT-only; recommendation can reach live control only through the guarded canary |
| `brain4_insurance_decision_shadow.yaml` | **Persistent/hysteretic insurance decision + guarded live canary input**, exact-ranked, <=3c and <=55% independent caps, no automation/action |
| `brain4_ranked_shadow.yaml` | **Exact stateful ranked replacement**; buy freshness binary feeds the guarded insurance canary, sell remains advisory-only |
| `brain4_shadow_scorecard.yaml` | **Unified eight-component shadow health/calibration/control audit — SHADOW observability only**, feeds no decision |
| `ev_modulation_shadow.yaml` | **Promoted live EV amperage law** despite the historical filename; publishes the target consumed by the sole EV-current writer |
| `ev_reserve_recovery_shadow.yaml` | **Persistent 35% -> 50% EV recovery policy — SHADOW only**, observed by the scorecard, feeds no live decision |
| `ev_charge_guard.yaml` | Gates Tesla charge current and owns the canonical unlatched expected top-up sensor (see §6) |
| `foxess_export_curtailment.yaml` | Curtails PV on negative export price (see §6) |
| `fox_corrected_counters.yaml` | Bias-corrected battery counters (see §7) |

Supporting engines include `config/scripts/brain4_ledger.py`,
`config/scripts/brain4_load_distribution.py`, and
`config/scripts/brain4_price_likelihood.py`, plus the solar sufficiency/archive,
insurance-decision and scorecard scripts; regression tests live under
`docs/brain_v4/Ground-Up-Model/tests/`.

The complete owner -> trigger -> input -> output -> consumer -> failure contract,
including physical writers, config-flow entities, events and persistent files,
is in `docs/brain_v4/BRAIN4_INTERFACE.md`. Its exact entity appendix and sole-
writer assertions are checked by
`python3 config/scripts/brain4_documentation_audit.py`.

Forecast freshness is relevance-aware. Amber buy/sell forecasts remain required
at all times. Solcast-today is required before dawn and while the sun is above the
horizon, but is deliberately ignored after sunset because no production remains
in that local day. `sensor.brain4_forecast_data_fresh` publishes
`required_entities`, `ignored_entities`, and `solar_relevance`; invalid sun data
fails conservatively by requiring Solcast. The operational live gate is otherwise
unchanged.

**Stale/superseded docs** — `docs/brain-handoff.md`,
`docs/brain-buy-sell-logic.md`, `docs/arbitrage-brain-behaviour.md`,
`docs/brain4-ha-implementation-spec.md`, and
`docs/brain_v4/Ground-Up-Model/ha/brain4_shadow.yaml` all describe the
**retired v2** brain or an early shadow-only Brain4. Do not treat them as
current.

## 3. ⚠️ `initial:` on input_number DISABLES state restoration

**The most important operational gotcha in this system.** In Home Assistant,
an `input_number` with `initial:` is **forced back to that value on every
restart** — it does not restore its previous state. **46 of the 63 active
`brain4_*` helpers** carry `initial:`; the remaining **17** deliberately restore
state (counts re-verified live 2026-07-31 against the entity registry, after the
documentation audit caught the previous "50 of 61" as stale — `brain4_daily_summary.yaml`
had added two helpers without an inventory update).

Count them at any time:
```bash
# helpers carrying initial: (reset on every restart) vs restoring state
curl -sk -H "Authorization: Bearer $SUPERVISOR_TOKEN" http://supervisor/core/api/states \
  | python3 -c "import json,sys; d=json.load(sys.stdin); \
    h=[e for e in d if e['entity_id'].startswith(('input_number.brain4_','input_boolean.brain4_','input_datetime.brain4_','input_select.brain4_','input_text.brain4_','counter.brain4_'))]; \
    i=[e for e in h if e['attributes'].get('initial') is not None]; \
    print(len(h),'total,',len(i),'with initial:,',len(h)-len(i),'restoring')"
```

An unexplained HA restart on **2026-07-15 21:45** silently:
- reverted `brain4_battery_friction_aud_per_kwh` 0.03 → 0.0 (which also made
  `battery_degradation_cost_today_aud` read 0),
- reverted `brain4_solar_haircut_pct` 25 → 35,
- **zeroed the corrected-counter accumulators** (3011.1/3716.4 → 0), making
  `fox_battery_counter_bias_since_cutover_kwh` meaningless (3739.99).

Found and fixed 2026-07-17. Rules going forward:
- **Tuning knobs**: the `initial:` IS the effective value after any restart, so
  it must equal the *intended* setting. Changing a knob only via the UI/API is
  **not durable** — edit the YAML `initial:` too.
- **Accumulators / persisted state** (`fox_corrected_*_total_kwh`,
  `fox_corrected_*_day_start_kwh`): must carry **no** `initial:` so HA restores
  them. Do not re-add it.
- Cost-basis helpers (`brain4_stored_cost_total`, `brain4_costed_energy_kwh`,
  `brain4_last_soc_kwh`) do still carry `initial:`, but this is **benign** —
  re-verified live 2026-07-17, not merely assumed: `needs_anchor` includes
  `trigger.platform == 'homeassistant'`, so the start trigger re-anchors them
  within seconds. Their `initial:` values (2.08 / 12.283 → a basis of 0.169) are
  fossils **copied from v2 at fork time** — see §3.1.

## 3.1 The v2 fossil — RETIRED 2026-07-17 (history, kept for context)

Brain4 was forked from "solar brain v2"/"arbitrage brain v2", and until
2026-07-17 **49 v2-era entities were still live and computing** beside Brain4
with near-identical names. That fork was the single biggest source of confusion
in the system and the root of most gremlins found in the 17 Jul audit —
including this document itself documenting the *wrong* margin knob
(`solar_brain_replacement_margin` instead of `brain4_replacement_margin`; both
existed, both read 0.05, so tuning the documented one silently did nothing).

**All of it is now gone: 49 entities → 0, plus the v1 controller and the cutover
machinery.** ~1,035 lines deleted across `templates.yaml`, `configuration.yaml`,
`automations.yaml`, `brain4_apply.yaml` and `brain4_shadow.yaml`, plus 15
UI-created template helpers in `.storage`, 3 UI helpers, and 34 orphaned registry
entries. **Brain4 is now the only automation in the config that writes
`select.fox_work_mode`** — verify with `grep -c fox_work_mode automations.yaml`
= 0 (the two remaining `select.select_option` calls target `select.house_energy`,
the tariff).

### What the retirement taught (read before deleting anything similar)

- **`templates.yaml` is NOT a v2 file.** Of 67 template entities only 20 were v2;
  **47 had to survive**, including Brain4's own dependencies
  (`house_overnight_energy_avg_7d_clamped`, `grid_export_power_kw`,
  `fox_home_load_power`, `grid_import_power_kw`). Surgical extraction, never
  file deletion.
- **15 v2 entities were not in YAML at all** — UI-created template helpers in
  `.storage/core.config_entries`, invisible to git and to slug-based greps (no
  `unique_id:` in any file). Map entities via `core.entity_registry` →
  `config_entry_id` instead, and delete via
  `DELETE /api/config/config_entries/entry/<id>`.
- **Deleting YAML entities leaves restored-ghost registry entries** and strands
  dashboard cards. Clear ghosts with websocket
  `config/entity_registry/remove`; check `lovelace.dashboard_brain4_shadow` (the
  only live dashboard — the rest are `.bak_`/`.pre_` backups), and note `chips:`
  is a card list naive cleaners miss.
- **`.storage` is not in git.** Back it up separately before touching it.
- Validate HA YAML with an `!include`-tolerant loader; plain pyyaml chokes.

### ⛔ The v1-era `arbitrage_brain_*` entities are NOT deletable

6 `arbitrage_brain_*` entities (no `_v2`) survive from an even older brain:
`arbitrage_brain_controller_armed`, `arbitrage_brain_manual_override`,
`arbitrage_brain_solar_headroom_buffer`, and
`sensor.arbitrage_brain_{decision,control_state,reason}`.

**On 2026-07-17 I initially recorded these as orphans that "nothing references".
That was WRONG and nearly caused real damage.** The sweep that produced it
checked YAML packages and the live dashboard — but **not `.storage` UI template
helpers**, which is exactly where the v1 brain lives. Re-checked against
`core.config_entries`:

| entity | feeds |
|---|---|
| `arbitrage_brain_solar_headroom_buffer` | legacy `EV Charge Recommendation` observer, plus Arbitrage Brain Decision/Reason; no longer gates live EV current |
| `arbitrage_brain_controller_armed` | Arbitrage Brain Control State |
| `arbitrage_brain_manual_override` | Arbitrage Brain Decision |
| `arbitrage_brain_decision` | Arbitrage Brain Reason |
| `arbitrage_brain_control_state` | Arbitrage Brain Reason |
| `arbitrage_brain_reason` | nothing |

Deleting them would have broken EV charging. **Do not remove them** without first
re-homing `arbitrage_brain_solar_headroom_buffer` out of `EV Charge
Recommendation` — the same pattern used to sever the v2 surplus dependency.

⚠️ **The lesson, twice learned:** a grep over `packages/` + dashboards is NOT a
dependency check on this system. The UI-helper graph in
`.storage/core.config_entries` is invisible to it, and both the v2 and v1 fossils
hid load-bearing links there. Always check `core.config_entries` options blobs
before declaring anything orphaned.

### Legacy EV recommendation observer still reads raw Fleet location

`sensor.ev_charge_recommendation` was re-homed into
`config/packages/ev_charge_guard.yaml` in E2. It uses fused plug/SoC but still
uses raw `device_tracker.eva_location`. Since E5 on 2026-07-23 it is a legacy
observer only: `sensor.ev_effective_charge_current` now consumes the promoted
modulation law directly, so this recommendation no longer gates live EV current.

The raw-location residual remains relevant because the promoted law also gates on
`device_tracker.eva_location`. A stale `Away` fails safely to 0 A, but can delay
home charging until Fleet refreshes. Do not remove the location gate without
explicitly addressing away-from-home AC charging.

Observed 2026-07-17 21:15: the raw location reported `Away` while the car was at
home and plugged in; it self-corrected when the car woke and Fleet repopulated.

⚠️ **Trip mode raises `ev_smart_target_soc` 80 → 100**, and it suppresses the
charge-limit sync — so the limit-sync test and the charging test cannot be run at
the same time (at 89% SoC a synced 80% limit means the car cannot charge at all).

## 4. Live tuning knobs (verified 2026-07-24 17:20 AEST)

| Helper | Value | Notes |
|---|---:|---|
| `brain4_battery_capacity_kwh` | 40.0 | Usable pack model |
| `brain4_charge_kw` | 9.9 | Requested Force Charge power before grid-cap limiting |
| `brain4_discharge_kw` | 9.9 | Force Discharge setpoint |
| `brain4_max_grid_draw_kw` | 14.0 | Site software budget; not an electrical protection setting |
| `brain4_grid_cap_margin_kw` | 1.0 | Subtracted from calculated grid headroom |
| `brain4_min_charge_kw` | 1.0 | Minimum safe Force Charge entry/continuation |
| `brain4_buy_limit` | 0.20 | Hard price ceiling for bridge-shortfall charging |
| `brain4_aggressive_buy_limit` | 0.06 | Aggressive cheap-buy line |
| `brain4_precharge_price_limit` | 0.10 | Cloudy-day pre-charge ceiling |
| `brain4_sell_soft_limit` | 0.15 | Populates the ranked sell window |
| `brain4_sell_hard_limit` | 0.35 | Unconditional sell line |
| `brain4_trade_target_soc` | 85 | Cap for ranked/bridge buys |
| `brain4_anchor_basis_cap` | 0.08 | Caps every cost-basis re-anchor |
| `brain4_battery_friction_aud_per_kwh` | **0.03** | Degradation in the sell bar |
| `brain4_min_profitable_spread` | 0.03 | |
| `brain4_round_trip_efficiency` | 0.88 | |
| `brain4_solar_haircut_pct` | **25** | |
| `brain4_replacement_margin` | 0.05 | Profit required above replacement cost. ⚠️ **NOT** `solar_brain_replacement_margin` — see §3.1 |
| `brain4_replacement_horizon_hours` | 24 | Cap on the replacement search. Backstop, not the normal control |
| `brain4_replacement_refill_window_hours` | 3 | **How long a refill takes**, not a search window. Sized to physics (~22.6 kWh at ~9 kW ≈ 2.5h). >4h breaks monotonicity — see the sensor note |
| `brain4_data_max_age_min` | 15 | Operational-source freshness ceiling |
| `brain4_rank_buy_slots` / `brain4_rank_sell_slots` | 6 / 6 | Ranked half-hour window sizes |
| `brain4_safety_buffer_kwh` | 1.5 | Untouched reserve in the bridge model |
| `brain4_large_load_allowance_kwh` | 2.0 | Prorated large-load allowance |
| `brain4_sell_buffer_soc` | 10 | Headroom above dynamic floor required to sell |
| `brain4_solar_spill_soc` | 95 | Spill recommendation SoC threshold |
| `foxess_curtail_price_threshold` | 0.0 | Curtail below this (minus hysteresis) |
| `ev_min_solar_surplus_kw` | 1.4 | EV solar-follow floor |
| `fox_phantom_discharge_kw` | 0.18 | Measured inverter self-consumption |

## 5. Decision model (as built)

**Buy side.** Priority order in `Brain4 Decision`: not-armed → hold current;
stale data → Self Use; **bridge SHORT + below target + `buy_now <= buy_limit`**
→ Force Charge; spike/hard sell; `aggressive_buy_ok`; `arb_buy_ok`; ranked
sell; solar spill; ranked buy; **pre-charge overnight**; else Self Use.

Every SoC threshold uses **hysteresis keyed off the live work mode**
(`99.5 if current_mode == 'Force Charge' else 98`) — both `aggressive_buy_ok`
and the pre-charge branch. Any new price/SoC threshold **must** get the same
treatment; bare cutoffs caused two separate flapping incidents.

**Bridge model.** Split horizon:
- *Day*: `brain4_bridge_required_kwh` = rolling load × hours-until-refill + (HW
  + EV + large load) prorated + safety.
- *Overnight*: `brain4_overnight_required_kwh` = **corrected EV-decontaminated
  load term (`sensor.brain4_shadow_overnight_load`, gated on `ev_subtracted ==
  true`)** + EV + safety, **live as of the Step 3 cutover (2026-07-24, commit
  pending)**. On any gate failure or unavailable/unknown shadow it falls back
  to the exact pre-cutover formula (`house_overnight_energy_avg_7d_clamped ×
  min(1, hours_until_dawn/10)`) — fail direction is toward the long-proven old
  number, never toward an untrusted one. `attributes.load_source` on the
  sensor reports which path is active (`shadow_decontaminated` /
  `fallback_sawtooth_mean`) — check this before trusting the number at a
  glance. Post-cutover, `sensor.brain4_shadow_overnight_required_kwh` (the
  Step 2/3 comparison shadow) now computes the same value as live by
  construction and is largely redundant; kept as a live cross-check. See
  §5.1 for why the old formula needed replacing and
  `docs/brain_v4/step3-overnight-load-cutover-design.md` for the cutover
  itself.

### 5.1 ⚠️ The overnight LOAD term — corrected analysis (2026-07-20; fix shipped 2026-07-24)

> **This section is now HISTORY, kept for context on why the Step 3 cutover above
> was necessary.** The live formula no longer has this defect (unless it has
> fallen back — check `load_source`). **An earlier version of this section (19
> Jul) claimed the term was "understated ~2x" and that both defects pushed the
> same way. That was WRONG.** It was derived from `sensor.fox_home_load_power`,
> which is itself biased (§5.2). The error is ~30% on a full night, and it
> **changes sign** through the evening. The methodological failure is recorded
> in the runbook: the model was validated against the same biased sensor it was
> built from.

**Defect 1 — sawtooth mean (real).** `house_overnight_energy_avg_7d` is a
`statistics` sensor with `state_characteristic: mean` (`configuration.yaml:457`)
over `sensor.house_energy_night` — **a utility_meter that resets daily**.
Time-averaging a resetting counter is meaningless: it reads **5.5 kWh** while the
meter's own `last_period` is **8.0 kWh**. It is the mean height of a sawtooth.

**Defect 2 — flat rate vs a peaked profile.** The night *tariff* window is
sunset→sunrise (17:11→06:36, ~13.4 h) and **does include the evening peak** (an
earlier claim that it excluded it was wrong — verified from `select.house_energy`
transitions). The problem is that one flat number is scaled linearly by
`night_frac = min(hrs/10, 1)` while true load is strongly **front-loaded**:

| | true median load |
|---|---|
| 17:00–18:00 | ~1.45 kW |
| 21:00 | ~0.86 kW |
| after midnight | ~0.38 kW |

**Net effect — the sign flips around 19:00–20:00:**

- **Early evening: understates by ~2–3 kWh** (true full night ≈ 8.0–8.4 kWh vs 5.5)
- **After 21:00: overstates by ~1.5 kWh** (applies a full-night figure to a
  remaining window that is nearly all cheap deep-night)

The late-evening overstatement is what makes it buy at ~21:00 when it need not.
On 19 Jul it bought 7.95 kWh where ~2 kWh would have done (~$1.00 wasted).
Evening grid charging totals 22.2 kWh / $6.02 over 14 days (~$157/yr).

**The early-evening understatement is the more dangerous half** — it can fail to
pre-provision before a heavy evening, hit the inverter floor, and import at the
33–38c peak.

**⛔ ORDERING CONSTRAINT — STILL FIX THE LOAD MODEL BEFORE THE EV TERM**, but for
a corrected reason. `overnight_required` also reserves for an EV charge the guard
will not deliver overnight (`ev_charge_recommendation` = "Wait for solar or cheap
price", 0 A; cheap line 6c vs an overnight floor of 14c) — ~5.7 to 9.5 kWh.
*Late* evening both errors inflate, so removing the EV phantom alone is safe.
*Early* evening the phantom partly offsets a genuine understatement, so removing
it first can under-provision exactly when the peak is most expensive.

### 5.2 ⛔ `fox_invbatpower` over-reports discharge by ~276 W — and what inherits it

Measured against **SoC drawdown as physical truth**, 8 clean nights (00:00–06:00,
no charging, no PV): `sensor.fox_invbatpower` over-reports battery discharge by a
median **276 W** (range 244–331 W) — a constant offset. This is the
phantom-discharge bias documented 15 Jul, which warned that *"any other consumer
still inherits the bias"*.

| sensor | error vs SoC | note |
|---|---|---|
| `sensor.fox_invbatpower` | **+276 W** | root cause |
| `sensor.fox_home_load_power` | **+273 W** | template: `pv + grid + invbatpower` |
| **`sensor.fox_load_power`** | **+87 W** | native register — **prefer this** |
| `sensor.fox_load_energy_today` | matches SoC 6/6 nights | native energy meter |

**Consumers (traced 2026-07-20):**

| chain | effect | status |
|---|---|---|
| `mean_1h` → `rolling_kw` → `bridge_required_kwh` | over-states DAY bridge by 0.27 kW × hrs-to-refill | **FIXED Phase A** — repointed to `fox_load_power` |
| `fast_soc_kwh` → `battery_soc_kwh` → `usable_battery_kwh` | under-states available battery, ≤0.75 kWh worst case | open (low priority) |
| `solar_surplus_power_kw` | EV solar-follow starts ~273 W late | open (conservative direction) |
| `solar_spill_recommended` | spills ~273 W late | open (conservative direction) |

**Both decision-critical chains pushed the same way — battery looks shorter than
it is → buys.** Cost basis and the tranche ledger are SoC-derived and unaffected.

**Shadow (feeds no decision):** `config/scripts/brain4_load_profile.py` builds a
**median** hour-of-day profile from recorder statistics for `fox_load_power` and
integrates it over the real night window; `config/packages/brain4_load_shadow.yaml`
exposes `sensor.brain4_shadow_overnight_{load,required_kwh,house_only_kwh,gap_kwh}`
plus `sensor.brain4_night_window_{hours,offset_h}`.

- **Median, not mean, across days** — the Tesla is house load, so nights the car
  charged sit in this data.
- The **EV term is derived** from the live sensor's own attributes, not
  reimplemented, so the shadow differs from live in exactly **one** term.
- Verify isolation:
  `grep -rn "brain4_shadow_overnight" config/packages/ | grep -v load_shadow` → 0.
- Cross-check that holds: shadow 9.69 kWh − (87 W × 14.4 h) ≈ **8.4 kWh** vs the
  utility meter's `last_period` **8.0 kWh**.

**Unresolved before any live cutover:** on nights the car *did* charge, its draw is
inside the profile while Brain4 adds EV demand separately via `ev_counted_kwh` —
consuming both would double-count. The median suppresses but does not eliminate
this. Resolve it as part of the EV-term fix, not before it.
- `brain4_house_load_rolling_kw` clamps the 1h mean to [0.2, 3.0] kW and, if the
  mean is unavailable, falls back to the 7-day overnight rate (~0.55 kW) —
  **never** raw instantaneous load.
- **EV demand** is counted only when `binary_sensor.ev_plugged_fused` is `on`
  AND is capped at real headroom: `min(arb_ev_forecast_kwh, max(0, (target −
  car_soc) × capacity/100))`. Reason `ev_at_or_above_target` when the car is
  full. Trip mode raises the target automatically.
- Hot water and large-load allowance are excluded from *overnight*.

**EV signals are FUSED (2026-07-17).** The brain no longer reads `tesla_fleet`
directly. It reads `sensor.ev_soc_fused` / `binary_sensor.ev_plugged_fused`
(`ev_charge_guard.yaml`), which prefer tesla_fleet and fall back to TeslaMate MQTT.

Why: tesla_fleet is **not** unreliable — time-weighted over 7 days it was unusable
only 0.2% (cable) / 0.1% (SoC). The gap is narrow but sharp: **an HA restart while
the car is asleep** leaves all 12 `eva_*` entities `unknown` until the car wakes,
possibly all night, and `ev_valid` needs both a plug signal and a numeric SoC. This
is failover, not replacement — check the `source` attribute (`fleet`/`teslamate`/
`none`) to see which path is live.

⚠️ **TeslaMate MQTT is RETAINED.** If TeslaMate dies its last values persist forever
and still look fresh (`last_changed` only moves on change). Every fallback is
therefore gated on `binary_sensor.teslamate_running` — an addon-health entity that
ships `disabled_by: integration` and was enabled via the entity-registry websocket
API. **Do not add a TeslaMate dependency without that gate.** Verified by stopping
the addon: fused sensors went `unavailable` rather than serving stale values, and
the brain fell back to EV-demand-0. Recovery took 10s.

**EV demand is sized against `ev_smart_target_soc` (80), NOT the car's own limit.**
Deliberate. `sensor.ev_charge_limit_effective` exposes the car's real limit (100 on
2026-07-17) and the sync automation below pushes the brain's target into the car.
Sizing against the car's 100% limit was considered and **rejected**: it would reserve
~7.7 kWh for a charge the EV guard blocks overnight (trough 16–20c ≫ the 6c cheap
line), making the brain buy at ~17c for a car that will not draw.

**`automation.ev_sync_car_charge_limit_to_brain4_target`** writes
`ev_smart_target_soc` into `number.eva_charge_limit` when the car is awake and they
disagree. Opportunistic — it **never wakes the car** (that costs range) and is
skipped in trip mode. `binary_sensor.ev_charge_limit_synced` shows drift; `off` with
`car_awake: false` is normal, `off` with the car awake means the push is failing.

**EV battery protection — the `ev_protect` branch (2026-07-17).** The Tesla is house
load, so in Self Use the FoxESS serves it **from the home battery** — even when the EV
guard believes it is charging "on cheap grid". Verified live: at 5c with bridge
SURPLUS, `aggressive_buy_ok` was False → Self Use → the car ate the battery, which
then refilled at ~17c.

The decision tree's **last branch before the `Self Use` default**:

```jinja
{% elif ev_protect %}   {# ev_drawing and buy_now <= replacement/rte + friction #}
  Force Charge
```

In Force Charge the inverter serves load from grid and does not discharge, so the grid
feeds the car — true even at 99% SoC. Placed last deliberately: it can only convert a
would-be Self Use, never override `armed`, `data_fresh`, bridge-shortfall charging, or
a sell.

**⚠️ CORRECTED 2026-07-17 21:45 after its first live exercise — v1 of this branch was
net NEGATIVE.** Force Charge does two things: (a) stops the battery discharging
[wanted] and (b) charges it from grid at `buy_now` [side effect, not wanted]. The
original test only weighed (a). Live on a trip-mode charge: the car drew 2 kW, the
branch fired at buy=0.22 (correctly under the 0.251 replacement bar), and the inverter
imported **11.28 kW — of which 7.44 kW filled a battery that was already COVERED**
(14.5 kWh stored vs 9.92 needed, and due to refill *free* on the next day's solar).
**$1.64/hr spent to save $0.06/hr.**

So (b) must also be acceptable — hence `ev_fill_ok`:

```jinja
ev_fill_ok = buy_now <= buy_aggressive or soc >= soc_charge_cutoff
ev_protect = ev_drawing and buy_now <= replacement_true_cost and ev_fill_ok
```

Only Force Charge at a price we would happily fill the battery at anyway (the same
`aggressive_buy_limit` = 6c line the EV guard calls "cheap grid"), **or** when the
battery is full enough that there is nothing to fill and Force Charge degenerates to
"serve load from grid" — the pure-win case. It still covers the real gap (the car
charging on cheap grid while the brain sits in Self Use letting it drain the battery)
and now correctly declines trip-mode charging at 22c and the 16-20c overnight trough.
New reason: `EV_DRAWING_FILL_TOO_DEAR`.

**The residual when it declines is tiny**: the car draws from the battery at ~25.5c
replacement vs ~22c to import — about 15c/hour on a 4.4 kW draw. The v1 "fix" cost
$1.58/hr to chase that.

**The test is not `buy <= 6c` for term (a).** The real question there is "is importing
for the car cheaper than draining the battery and refilling it later?" — the sell
gate's own economics, `buy_now vs replacement/rte + friction` (~25c). Verified by
render before deploy:

| price | car drawing | result |
|---:|---|---|
| 5c | yes | **Force Charge** — grid feeds car |
| 20c | yes | **Force Charge** — still under the bar |
| 25c | yes | Self Use — battery is cheaper |
| 37c (peak, trip mode) | yes | Self Use — draining the battery genuinely IS cheaper |
| 5c | no | Self Use — nothing to protect |

`binary_sensor.ev_drawing_power` needs **three** independent signals (TeslaMate alive
+ `charging_state == 'Charging'` + `charger_power > 0.5`) because retained MQTT means
a dead feed keeps asserting its last value; a stale ">0 kW" would buy power for
nothing. Reasons: `EV_PROTECT_GRID_FEED` / `EV_DRAWING_BATTERY_CHEAPER`.

**Watch for flapping**: a car cycling near the price bar could chatter the work mode.
If it appears, add hysteresis (same trap as the SoC cutoffs, fixed 14/15 Jul).

**Deliberately NOT wired in**: TeslaMate's `latitude`/`longitude`/`location_raw`/
`geofence`/`doors`/`locked`/`user_present`/`speed`/`heading`/`shift_state`. No
arbitrage value, and it rides the same `core-mosquitto` broker whose `addons`
credential is in git history (§12).

**Sell side** (still **never executed once** — the only unproven path in the system):
a sell needs a ranked sell window (or spike, or ≥ `sell_hard` 0.35) **AND**
`replacement_risk_acceptable`, `cost_basis_valid`, `battery_sell_allowed`, SoC
> `sell_floor`, and `profitable_sell`.

Two **independent** economic tests must BOTH hold. Rewritten 2026-07-17 — the
older description of a flat `expected_replacement + 0.05` margin is gone, and so
is that formula:

| Test | Formula | Live 17 Jul |
|---|---|---:|
| Cost basis (sunk cost) | `cost_basis/rte + friction + spread` | **15.1c** |
| Replacement (forward cost) | `replacement/rte + friction + margin` | **28.3c** |

The binding bar is the **higher** of the two. The old replacement test applied a
flat margin to the RAW replacement price with no rte/friction, opening a window
where a sale was approved at a real loss.

`expected_replacement_price` is the **chronological mean of `[refill, refill +
refill_window]`** — what a refill actually costs — *not* the cheapest slots in
some window. A cheap slot is only a valid replacement price if the battery can
survive long enough to reach it; a sale drives SoC to `sell_floor_soc`, which is
sized to only just reach the refill, so the battery has no capacity to wait for
anything cheaper. See the long note on that sensor before changing it — two
earlier formulations were wrong in opposite directions.

Why it rarely fires is **correct, not broken**: the winter export peak (~16c)
does not cover the overnight rebuy (~17-20c) plus round-trip losses.

## 6. EV charging (`ev_charge_guard.yaml`)

E5/E6 went live on 2026-07-23. `sensor.ev_effective_charge_current` now consumes
the promoted modulation law at `sensor.ev_shadow_target_amps` (historic entity
name retained) and fails closed to 0 A. Since the dedicated circuit installation
on 2026-07-28, both independent clamps use
`number.eva_charge_current`'s runtime reported maximum (32 A at the 2026-09-07
snapshot); they fall back to the former 12 A limit only when that attribute is
unavailable.

Automation `1778531474733` is the only active EV-current writer. It writes only
`number.eva_charge_current`; **0 A is pause/stop** and positive targets are
modulated up to that runtime hardware ceiling. It triggers on target, enable, fused plug, unexpected
measured draw, Tesla setpoint reset, TeslaMate recovery, and a `/5` backstop.
It will not write unless the fused plug is on and TeslaMate is alive.
`switch.eva_charge` has been retired from both control and verification.

The promoted law permits the below-reserve/trip overrides, cheap grid
(`buy <= ev_cheap_charge_price`), Force Charge under `brain4_buy_limit`, battery
spill, or measured solar surplus; otherwise it selects 0 A to protect the home
battery. From 2026-07-24 every positive branch also consumes
`sensor.ev_laundry_circuit_status`: `Idle` permits the runtime hardware ceiling, `Active`
de-rates to `input_number.ev_low_charge_current` (6 A), and `Heavy` or an invalid
laundry state fails closed to 0 A. Laundry safety outranks reserve/trip
overrides.

**Expected top-up feedback repair (live 2026-07-23).**
`sensor.ev_smart_expected_topup_kwh` is now a version-controlled template in
`ev_charge_guard.yaml`, using fused SoC plus the current policy target, reserve
and range buffer. It no longer reads
`input_number.arb_ev_expected_kwh_today`, so the compatibility value cannot feed
back as its own minimum. Charging power × two hours remains visible only as the
diagnostic attribute `charging_continuity_floor_kwh`; it is not a state floor.

Automation `1778457788438` is now strictly one-way: canonical sensor ->
`input_number.arb_ev_expected_kwh_today`; unavailable input holds the prior
register and disabled smart charging clears it. `sensor.arb_ev_forecast_kwh`
continues to mirror that compatibility path, and all live Brain4 consumers still
apply plug validity and physical target-headroom caps. The cutover preserved the
canonical entity ID with no `_2`: at 56% / 80% / 70 kWh it changed the stale
25.9 kWh latch to 16.8 kWh, matching the pre-existing Brain4 cap. This fixes the
feedback defect only; it does not implement the future 35% -> 50% recovery
policy.

Do **not** use `arb_solar_pressure_kwh` for source gating — it is a 24h
**forecast** and reads high at night.

An unplugged Tesla can renegotiate its inactive requested-current value back to
16 A; this was observed again at 14:27 on cutover day. That number is not physical
draw. Do not command an away car merely to make the display read 0. The fused
plug event is responsible for clamping the request to the runtime hardware ceiling when the car returns.
Verify physical behaviour with
`sensor.eva_teslamate_charger_actual_current`,
`sensor.eva_teslamate_charger_power`, and `sensor.fox_load_power`.

**EV voltage shadow (live read-only 2026-07-24).** TeslaMate's
`teslamate/cars/1/charger_voltage` topic is now exposed as
`sensor.eva_teslamate_charger_voltage`. Native config-flow helpers gate it on
TeslaMate liveness and >=5 A actual draw, calculate Fox grid minus charger
voltage, and combine two warnings in
`binary_sensor.ev_voltage_sag_shadow`: charger voltage below 210 V or a
Fox-to-car drop above 10 V, each with hysteresis. Idle/invalid input is
unknown/unavailable rather than falsely healthy. This chain has no automation,
Tesla write or Brain4 consumer. Tesla Fleet's official `recent_alerts` endpoint
is available in the installed API library but is not exposed by HA Core; the
credential-safe custom-consumer design is documented, not deployed. See
`docs/brain_v4/ev-voltage-alert-observability.md`.

*Known residual*: in FoxESS Self Use, cheap-grid EV charging still pulls from
the battery before grid until the FoxESS floor. Eliminating that needs Brain4/EV
coordination (not built).

## 7. Curtailment + corrected counters

**Curtailment** (`foxess_export_curtailment.yaml`, enabled): clamps
`number.fox_export_power_limit` to 0 when feed-in ≤ threshold − hysteresis,
restores 30000 above threshold + hysteresis; writes only on change; **fail-safe
restores export** if disabled or the price sensor is stale. Use the integration
entity — a previous attempt failed writing a *guessed raw modbus register*
(51803). **Verified in production 2026-07-16 14:55–15:45**: curtailed on a
negative price, held through a noisy zero-crossing without flapping, restored
cleanly at +6.5c.

**Corrected counters** (`fox_corrected_counters.yaml`): the FoxESS lifetime
registers overcount discharge by ~4.3 kWh/day (~180 W inverter self-consumption
metered as battery discharge; flat vs PV). Sign convention: **positive
`fox_invbatpower` = DISCHARGING**. The cost basis is SoC-reconciled
(`brain4_last_soc_kwh`) and does not use the biased registers. Corrected
accumulators re-seeded **2026-07-17 09:10** (cutover); `fox_battery_counter_bias_since_cutover_kwh`
should grow ~4.3 kWh/day.

## 8. Brain4.1 tranche cost basis — SHADOW

Per-parcel cost tracking computing in parallel; the live sell bar still uses the
blended basis. Design + locked decisions:
`docs/brain_v4/brain4.1-tranche-cost-basis-design.md`. **Do not flip DECISION 2
until the shadow review passes.**

⚠️ **Caveat on its value case**: the original estimate compared export price to
the *cost-basis bar* only. The actual binding constraint is the
**replacement-risk gate and the empty ranked window** (§5) — neither of which
the tranche model changes (the design deliberately keeps the replacement gate).
It may unlock far fewer sells than first estimated. The shadow review must test
against the replacement gate, not just the bar.

### 8.1 Read-only Recorder replay — engine passes, value gate does not (2026-07-20)

Local harness: `scripts/brain4_ledger_replay.py`. It issues SELECT-only Recorder
queries over SSH, runs the version-controlled `config/scripts/brain4_ledger.py`
engine locally, and writes reports only under `/tmp` by default. It never calls an
HA service and never writes the live ledger files.

**Golden-period benchmark:** seeded from the first successful one-to-two-tranche
transition after the 19 Jul shell-command repair and compared against 273 recorded
`sensor.brain4_ledger` observations through 20 Jul:

- maximum total error **0.000000 kWh**; median **0.000000 kWh**
- tranche-count agreement **100%**
- maximum blended-basis error **$0.00001/kWh**; cheapest-cost error **0**

**30-day historical replay:** 10,469 ticks (8,640 periodic + 1,829 SoC), 82
invalid-SoC ticks safely skipped, zero SoC/ledger drift, maximum 17 tranches. Four
starting bases (4c, 8c, 12c, and the historical live basis) converged to the same
ending ledger; a separate 3-day replay also fully washed out all four seeds.

**Economic result:** the replay produced 4,622 five-minute intervals where the
cheapest-tranche bar cleared but the incumbent blended bar did not. **Zero** also
cleared the corrected forward replacement bar. Replacement inputs were valid for
99.68% of ticks; the closest interval (17 Jul 16:35) still missed by
**$0.002159/kWh** (11.0c export vs 11.2159c replacement bar). Thus DECISION 2
would have changed **zero observed sell decisions** over the retained month.

At the final comparison the reconstructed ledger was 16.128 kWh at 1.913c blended /
0.040c cheapest / 5 tranches, while the live migration shadow was 16.116 kWh at
6.037c blended / 1.036c cheapest / 6 tranches. Magnitude agrees to 0.012 kWh; cost
composition does not, because the live tick was dead for two days and retained its
migration seed. Do not overwrite `/config/brain4_ledger.json` from replay output.

**Decision:** keep Brain4.1 shadow-only. The replay validates the Python engine and
shows three uninterrupted days are enough for seed washout, but it does not validate
HA orchestration or live actuation and it found no replacement-aware value case.
The repaired live soak began ~19 Jul 21:45; retain at least the original 3-day
minimum (~22 Jul 21:45) and do not cut over without a fresh value review.

## 8.2 Statistical load and price outlooks — SHADOW (2026-07-21)

Three new observation entities are isolated in
`brain4_statistical_shadows.yaml`: `sensor.brain4_load_distribution_shadow`,
`sensor.brain4_price_likelihood_shadow`, and
`sensor.brain4_statistical_outlook_shadow`. They have no automation/action and no
consumer in Brain4, EV control, or inverter actuation.

The load model uses native `fox_load_power` long-term statistics and emits
P10/P50/P90 for the real night window, weighted by recency, circular season,
weekday/weekend and a light BOM weather match. It is whole-site load including
EV history; its P90 must not be added to a separate EV reserve.

The price model uses season/recency/day-type weighted actual Amber prices plus
the latest permanent forecast archive. Forecast residuals are calibrated by
horizon, but influence grows by distinct archive days and is capped. Local
weather is deliberately not applied a second time because Amber's forecast
already includes market/weather effects.

First pre-deployment live run: load 204 sample days / 81.0 effective days,
P10/P50/P90 8.471/10.043/18.500 kWh (`medium`); price 234 sample days / 100.5
effective days / 4 calibration days, 86.9% chance of <=10c buy and 12.1% chance
of clearing the live 15.34c sell bar (`building`). Full design and promotion
gate: `docs/brain_v4/statistical-shadow-design.md`.

## 8.3 Solar sufficiency and midday insurance — SHADOW (2026-07-22)

`brain4_solar_sufficiency_shadow.yaml` publishes
`sensor.brain4_solar_sufficiency_shadow` (dawn-shortfall probability) and
`sensor.brain4_midday_insurance_shadow` (conservative grid kWh). No Brain4, EV,
or inverter path consumes either entity.

The SELECT-only model combines remaining Solcast P10/P50/P90, 29 days of
forecast-vs-actual calibration, same-day PV capture, forecast revisions,
historical daylight demand, the statistical night-load distribution, current
battery energy/floor/safety, and existing ranked-buy prices. Weather is
context/confidence only because Solcast already models it.

The calibrated risk/recommendation remains useful, but the ranked-dependent
`insurance_action` is currently untrusted because of the interval defect
documented in §8.6.

A separate 30-minute automation appends the full Solcast curve to the dedicated
`brain4_solar_forecast_archive` table. It does not mutate Recorder or HA state.
At first verified live run the archive held 96 slots / one snapshot / two
Brisbane target days; the model had `error: null`, confidence `medium`, and
historical capture P10/P50/P90 0.534/0.692/0.815. At night, with about 17.7 kWh
stored, it reported 0% shortfall, 0.0 kWh insurance and roughly 3.0 kWh
conservative dawn margin.

**Daylight endpoint repair, 2026-07-23.** The first post-sunrise run exposed that
Recorder's latest `sun.sun` row retained `state: above_horizon` but not the
volatile `next_setting` attribute, causing the isolated engine to return a
`fromisoformat` TypeError and leave the pre-dawn state displayed. The engine now
prefers a valid recorded `next_setting` and otherwise uses the end of the final
positive Solcast half-hour slot. It publishes `daylight_end_at` and
`daylight_end_source`. Regression tests cover both paths; the repaired live run
used `solcast_last_positive_slot`, returned `error: null`, and remained isolated.

Keep this model separate in future Brain iterations. Promotion requires archive
depth, calibrated probability/coverage scoring, counterfactual value replay,
persistence/hysteresis, energy/SoC caps and explicit cutover approval. Full
design: `docs/brain_v4/solar-sufficiency-shadow-design.md`.

## 8.4 Insurance charge decision — guarded live canary (2026-07-24)

The 2026-07-24 canary repairs the known interval defect by consuming
`sensor.brain4_ranked_shadow` directly. Its plan preserves exact
`start_time`/`end_time` and mixed 5/30-minute durations, requires engine status
`ok`, and treats ranked data older than three minutes as invalid.

`binary_sensor.brain4_insurance_canary_charge_request` is the sole new live
consumer. It fails closed unless all of these are true:

- `input_boolean.brain4_insurance_canary_enabled` is on;
- the same-day two-scan insurance latch is healthy, medium/high confidence and
  still requests at least 0.1 kWh;
- the freshness-enforcing exact ranked-buy binary is on;
- current price is at or below
  `input_number.brain4_insurance_canary_price_ceiling` (3c/kWh);
- current time is inside the 09:00-16:00/daylight insurance window; and
- fast SoC is below the lower of the model target and
  `input_number.brain4_insurance_canary_max_target_soc` (55%), with a 0.5%
  release margin.

The request is checked immediately after Brain4's armed/data-fresh gates and
emits `Force Charge`; the reason twin emits `INSURANCE_CANARY` with price, SoC,
target, risk and planned kWh. It does not bypass `brain4_apply.yaml`: that
remains the only work-mode writer and independently caps inverter charge power
to the remaining battery-aware headroom under the 14 kW site budget and 1 kW
margin.

EV coordination uses the same mode, without a second inverter writer. During a
qualified Force Charge, the EV receives up to the runtime hardware ceiling at laundry `Idle`, 6 A at
`Active`, and 0 A at `Heavy` or invalid laundry state. EV demand is part of site
base load, so it gets priority and the inverter charge setpoint receives only
the remaining safe headroom. If the EV reaches its 80% target it returns to 0 A;
if the house reaches its capped insurance target, the insurance request drops.
That 55% cap is scoped to the insurance branch. While the EV is still physically
drawing at <=6c, the pre-existing `EV_PROTECT_GRID_FEED` branch may independently
retain Force Charge to avoid draining the house battery, so house SoC can rise
above the insurance target. The site cap and EV 12/6/0 A limits still apply.

Rollback is immediate and non-destructive: turn
`input_boolean.brain4_insurance_canary_enabled` off. Brain4 then recomputes its
normal policy; no separate canary automation or actuator remains active.

### Historical shadow development evidence (2026-07-23)

The original 2026-07-23 package published only
`sensor.brain4_insurance_decision_shadow`. The Python engine remains
structurally unable to act: it has no HA token, performs SELECT-only Recorder
queries and writes no helper, state table, inverter, EV or `.storage` surface.
The package gained the separately gated request and helpers described above on
2026-07-24.

The state machine restores its prior latch from Recorder only within the same
Brisbane `decision_date`, preventing a previous day's risk from arming the next
day. Entry requires two
consecutive healthy medium/high-confidence scans with shortfall risk >=40%, at
least 1.0 kWh recommended and daylight active. Release requires two consecutive
scans with risk <=20%, recommendation <=0.5 kWh, or target reached. Risk between
20% and 40% holds the prior state. Invalid/stale data may preserve the displayed
latch for audit continuity but always forces `would_charge_now: false`.

At the time, the planner re-bounded the source recommendation against current fast battery
energy, capacity, RTE, target SoC and a 15 kWh ceiling. It then chooses the
cheapest eligible slots exposed by `sensor.brain4_ranked_buy_window`, limited to
today's 09:00-16:00 insurance window and never after daylight end. Attributes
show proposed and actually schedulable grid/battery kWh, target SoC, current
Fox force-charge power, required duration, selected prices/ranks/timestamps,
cost, uncovered energy, next start and whether it would charge now.

That original ranked source lost Amber's mixed-duration interval boundaries.
This was repaired on 2026-07-24 as documented above; the historical values below
record what the earlier implementation displayed and do not prove deliverable
timing.

The pre-deployment live-Recorder dry run at 10:46 AEST entered after two scans at
71.9% risk. With battery already at 41.6%, it reduced the source's 15.0 kWh
recommendation to 12.545 kWh, selected four 3c/kWh slots from 11:15 to 13:04,
and targeted 69.2% SoC at the observed 8.0 kW charge setting. It reported
`waiting_ranked_buy` and `would_charge_now: false`. Full policy, isolation,
status meanings and future-use instructions:
`docs/brain_v4/insurance-decision-shadow-design.md`.

After valid config and a `command_line.reload`, the 10:51 live refresh restored
`previous_latched: true` from its first Recorder row and reported `held`, proving
reload persistence. With updated source/battery evidence it proposed 14.907 kWh
at the observed 7.8 kW, planned four 3c/kWh slots from 12:00 to 13:54, targeted
76.5% SoC, and remained `would_charge_now: false` with `error: null`. The unified
scorecard then reported all 6/6 components healthy. Brain4's existing Force
Charge had begun at 10:25, 25 minutes before this entity existed, and remained
audited as a live Brain4 transition—not a shadow action.

Final same-day-scope hardening added `decision_date`. The first reload after that
change deliberately rejected older undated latch rows and showed `arming` (fail
closed). Two normal entity updates then produced `entered` with two consecutive
healthy source scans; the next decision-only update restored the dated row as
`previous_latched: true`, transition `held`. The final verified plan was 14.982
kWh to 79.2% SoC, still `would_charge_now: false`; scorecard health remained 6/6.

## 8.5 Unified shadow scorecard — OBSERVATION ONLY (2026-07-22)

`sensor.brain4_shadow_scorecard` consolidates eight-component
availability/age, completed-window load quantile coverage, completed 24-hour
price Brier scores, ranked-engine soak, EV modulation/recovery evidence, ledger
freshness, archive depth, and a 24-hour work-mode audit. It is produced by a
SELECT-only script with no HA token; its package defines no action or automation,
and no live controller consumes it.

First live run at 21:28 AEST: all 5 components healthy, ledger age 1.1 minutes,
one completed load outcome, one completed price outcome, 24.0 EV-observed hours,
and three historical unaudited mode transitions. Status was correctly
`attention`: two rows were the 30-second Back-up readback transient and one was
the now-removed legacy cheap-price writer. Those rows remain visible for their
24-hour audit window even though the writer is gone.

The 2026-07-23 expansion added the exact ranked engine and EV reserve-recovery
shadow. At 20:53 AEST all 8/8 components were healthy and status remained
`building`: ranked was `ok` with 11 buy schedule rows but zero completed soak
days; recovery was `target_reached` at 56%, 0 kWh and 0 A with one observation
day and zero natural episodes. The scorecard now explicitly lists ranked
eligible/zero-eligible days and EV recovery plan/opportunity/source-blocked/
uncovered days.

Expected promotion gaps are maturity blockers, not false health failures:
`ranked_completed_days_lt_3`, missing eligible/zero-eligible completed days,
`ev_recovery_observation_days_lt_7`, no natural recovery episode, the default
06:00 departure contract, and source coordination not ready. Missing/stale/error
components, ranked `fail_closed`, or a recovery isolation-contract breach still
produce `degraded`.

The next refresh also proved the input-alert path. Tesla Fleet location and
charge-current entities became `unavailable` at 20:59; recovery reported
`invalid`, `location_invalid` and strict 0 A. After a targeted update at 21:02,
the scorecard reported `attention` with `ev_recovery_inputs_unhealthy`, still
8/8 infrastructure components healthy and `error: null`. This external input
transition preceded the final reload and was not caused by the scorecard.

Use this as a triage and promotion-review surface, not as a decision input. Follow
each finding into the owning shadow, require independent completed days, replay a
bounded policy, and obtain explicit cutover approval. Full definitions, maturity
gates, isolation checks and future-Brain sequence:
`docs/brain_v4/shadow-scorecard-design.md`.

## 8.6 EV reserve-recovery policy — ISOLATED SHADOW LIVE (2026-07-23)

`sensor.ev_reserve_recovery_shadow` is now a live observer implementing the
audited policy in `docs/brain_v4/ev-reserve-recovery-shadow-design.md`:

- recovery latches after two healthy SoC observations at/below 35%;
- it targets 50%, not the ordinary 80% target;
- it ranks enough exact Amber intervals inside 21:00-06:00;
- an emergency tier begins at/below 20% and initially targets 25%;
- the latch and plan persist across restart and midnight through Recorder
  attributes, with revision/episode invalidation and replan hysteresis; and
- it remains structurally isolated: one SELECT-only `command_line` sensor, no
  HA token, automation, action, helper or live-control consumer; the unified
  scorecard is its sole general observability consumer.

The implementation parses raw exact Amber mixed 5/30-minute boundaries and
treats `nem_date` as an end fallback only. It does not rely on the defective
incumbent `sensor.brain4_ranked_buy_window` or on the soaking replacement for
schedule capacity. It derives conservative delivered power from recent 12 A
physical sessions (capped at 2.3 kW), uses 20c preferred / 21c soft / 25c
absolute ceilings, a 15-minute reserve, two-scan entry/release, a 20-minute
segment hold and an AUD 0.10 replan threshold. A hard-price breach bypasses the
hold.

Pure tests pass 39 checks, including interval arithmetic, persistence,
invalid-input hold, plug disagreement, TeslaMate loss, laundry de-rating,
current-price disagreement, hard-price release, 16 A renegotiation and
source-coordination blocking. The SELECT-only replay scored 30 complete price
nights:

- simulated recovery target success 30/30;
- 28 nights used the 20c preferred tier and 2 used the 21c soft tier;
- median realised cost AUD 2.04 and median missed-cheaper regret AUD 0.042;
- actual settlement price exceeded the selected forecast ceiling on 10 nights;
- both retained <=35% plug arrivals were coverable by forecast capacity; but
- one of those two cars departed before the planned overnight completion.

That final finding means a departure-aware deadline contract is a live-promotion
requirement, not optional optimisation.

First live verification at 20:29 AEST found the car plugged at 56%. The shadow
correctly reported `target_reached`, zero recovery kWh, restored persistence,
healthy inputs and no error. It separately reported the ordinary 56% -> 80%
opportunity as 18.667 kWh grid/16.8 kWh stored. The source coordinator is
deliberately `false`, so the only blocker was
`source_coordination_not_ready`, `would_charge_now` was false and
`would_command_amps` was 0.

The live EV law remains unchanged at its current 55% immediate reserve and 80%
ordinary target. Promotion remains blocked by:

1. a trustworthy departure/deadline input and replay of early-departure cases;
2. dedicated-circuit commissioning or preservation of the laundry gate;
3. a site coordinator proving source, battery direction and combined grid
   headroom while preserving Brain4 as sole work-mode writer;
4. atomic version-controlled recovery-vs-ordinary target/top-up migration;
5. clean live soak, including a real <=35% episode and forecast-vs-actual price
   behaviour; and
6. explicit cutover approval.

## 8.7 Step 6a — minute-weighted replacement price — ⛔ RETIRED 2026-08-01

**DECISION: RETIRED WITHOUT PROMOTION.** v3
(`sensor.brain4_expected_replacement_price`) remains the live replacement-price
source indefinitely. Full rationale and the retirement procedure:
`docs/brain_v4/step6a-retirement-decision-20260801.md`.

**Why:** the analysis was sound but the value did not justify the completion
cost. Median price delta **+0.0003/kWh**, balanced both ways, on a sell path that
has **never executed a trade**. Six review rounds; the last four were about the
guards rather than the change, and a circular dependency (proof-of-consumers
required before the cutover that creates the consumers) had no exit that did not
involve either deploying or stopping.

**⛔ THE FINDING THAT SURVIVES — read before touching the bridge horizon.**
`hours_until_refill` answers "when does cheap energy START"; the bridge asks "how
long must the battery carry the house, and how much reserve must be restored".
Reusing one as the other, at 2026-07-17 13:01: horizon 24 h → 0 h, bridge
required 79.5 → 1.5 kWh, status `SHORT` → `SURPLUS`, cancelling a real
`BRIDGE_SHORT` recovery Force Charge at 50% SoC. **Arrival at a cheap interval is
the start of replenishment, not proof that replenishment is complete.** Protected
by a permanent fixture in `test_brain4_replacement_engine.py`.

**Kept:** the engine + fixture, `brain4_scope_audit.py` + its 21 adversarial
tests, `brain4_regression.py`, the expanded documentation audit, the repaired and
proven backup path, and `docs/AI_WRITE_SYNC_PROTOCOL.md`.

**Also still true and unfixed (unchanged by this decision, present all along):**
`sensor.brain4_hours_until_refill` cannot report `0.0` when the current interval
is already at or below `buy_limit` — it reports the time until the *next* slot's
end.

### Historical detail (kept for context)



Two inert shadows implement the Step 6a replacement-price rewrite. Neither feeds
any decision; `sensor.brain4_expected_replacement_price` (v3) still feeds every
consumer.

| Entity | Package | Role |
|---|---|---|
| `sensor.brain4_replacement_v4_shadow` | `brain4_replacement_v4_shadow.yaml` | **Jinja port — this is what would go live** |
| `sensor.brain4_replacement_shadow` (+ `_age`) | `brain4_replacement_shadow.yaml` | Python reference surface, `command_line` |

Reference engine `/config/scripts/brain4_replacement_engine.py` (pure, no IO),
139 engine/surface tests, **mutation-verified** — breaking weighting, union/overlap,
freshness, input validity, the current-interval fix or coverage fails the suite.

**What v3 gets wrong** (all measured, not theorised): it takes an *unweighted*
mean over mixed 5- and 30-minute Amber slots; has no coverage gate; does not
de-duplicate overlaps; and treats `nem_date` (the interval END) as the slot's
position. Live 2026-07-31: eleven cheap 5-minute slots were 55 of 180 window
minutes but 11 of 16 entries, giving 0.0964 against a minute-weighted 0.1259.
A refill happens over time — at ~9 kW a 5-minute slot delivers ~0.75 kWh against
a ~22 kWh refill — so minutes are the honest weight.

Separately, **`sensor.brain4_hours_until_refill` can never report 0.0**: Amber's
forecasts array excludes the in-flight interval and the sensor compares
`nem_date`. Live: buy $0.09 against a $0.20 limit reported 0.12 h, shifting the
whole 3 h window late.

**Replay** (1458 snapshots, 30-min sampling, 1–31 Jul, recorder `states`; the
`amber_forecast_archive` table cannot support it — no interval boundaries, the
documented Step 7 gap): `coverage_ok` TRUE **1458/1458**; price delta mean
+0.0033, median +0.0003, balanced 46.6% higher / 44.4% lower; 114 snapshots
(7.8%) flip a 30c sell decision; `hours_until_refill` corrected in **71.9%**
(median shift 10.2 min, max 150 min); zero overlapping and zero invalid slots.
The four largest downward corrections (to −0.4758) are price spikes where v3's
unweighted mean let 5-minute spike slots produce a $0.59 replacement price.

**Jinja parity** with the reference engine, rendered at the same instant, three
runs: exact on price and on every field (`coverage_ok`, `slots_used`,
`covered_min`, `hours_until_refill`, `refill_selector`). Note the published
`parity_delta_vs_engine` attribute is **not** the parity test — the two sensors
run on different cadences (Python 5 min via recorder, Jinja 1 min live), so a
small delta is sampling noise; read it with `python_engine_age_min`.

**Pricing-only shadow is safe; final promotion decision `FAIL` (2026-08-01).**
Root `configuration.yaml` is now scanned, discovered paths are de-duplicated and
the predecessor fault signatures are tested. Promotion still fails: the intended
two-file/three-consumer cutover is absent; the new rendered harness tests
constructed gate/outcome snippets rather than the actual decision, reason and
risk templates; and active-surface discovery false-passes a consumer reached
through a file include nested inside another included file. The proof also gets
401 responses in the Core-container context used by the normal regression and is
not a required regression stage. Latest final review:
`docs/brain_v4/step6a-final-promotion-review-20260801.md`.

**⛔ WHOLE-PATH CUTOVER NO-GO — WIDENED REPLAY FOUND A BRIDGE REGRESSION.**
The latest full-July replay covered 1,470 samples and 27 natural `BRIDGE_SHORT` Force
Charge samples.
At 2026-07-17 13:01 AEST, correcting the refill horizon 24 h → 0 h collapsed
bridge required 79.5 → 1.5 kWh, changed the day gap +20.0 → −14.5 kWh and would
change status `SHORT` → `SURPLUS` during an actual `BRIDGE_SHORT` Force Charge.
Replacement pricing needs the start of refill; the bridge needs reserve through
recovery. Keep those horizons separate, or hold `SHORT` until reserve is
restored. Add this sample as a regression fixture and require zero lost recovery
requests across all 27 episodes before any whole-path cutover. Full evidence:
`pending-improvements-re-review-20260731.md`.

Full design, verifiable claims and the proposed cutover diff:
`docs/brain_v4/step6a-replacement-minute-weighted-design.md`.

## 9. Verified performance (recorder, 2026-07-17)

| Metric | Before | After |
|---|---:|---:|
| Force Charge above `buy_limit` | 88 events in 2 weeks (to 40c) | **0** |
| Evening-peak (16–21) imports | 138.6 kWh (June) | **0.0–0.1 kWh/day** |
| Cost-basis re-anchor churn | 12 of 28 days | **0** since SoC-reconcile |
| Work-mode changes | 34–59/day | 21 → 9 across the 16 Jul fix; 0 overnight |

Residual: a benign `Self Use ↔ Feed-in First` solar-spill toggle (battery full,
export near the soft limit) — candidate for the same hysteresis treatment.
Morning (6–8am) imports of 3–5 kWh/day at ~19–20c persist: allowed because
they're under `buy_limit`, which does double duty as refill-detector and ceiling.

## 10. Diagnostics that actually work

- **Recorder MariaDB is the best tool.** `ssh ha 'PW=$(sed -n "s/^brain4_recorder_db_password: *//p" /config/secrets.yaml | tr -d "\""); MYSQL_PWD="$PW" mysql -h core-mariadb -u homeassistant homeassistant -e "SQL"'`
  — statistics back to Nov 2025, states ~30 days.
  **The server timezone is AEST: `FROM_UNIXTIME()` already returns AEST — never
  add `CONVERT_TZ(+10)`.**
- HA API is **HTTPS with a self-signed cert**: `curl -sk https://homeassistant:8123/...`
  (plain HTTP returns an empty reply).
- `/config` is root-owned; the SSH user has passwordless `sudo` — write with
  `sudo tee`.
- Per-decision CSVs: `/config/brain4_logs/brain4_YYYY-MM-DD.csv` (nightly export).
- A sensor with **`"restored": true`** is a **registry ghost** no platform owns —
  check for a **duplicate `unique_id`** before assuming the integration broke.
  (`brain4_house_load_mean_1h` sat "broken" 35h for exactly this reason; an
  orphan held the entity_id and the real sensor ran at `..._2`.)

## 11. Open items

- **MQTT credential rotation** — zigbee2mqtt broker password is in git history
  in plaintext (local-only, private repo, low risk). Not rotated; needs a
  decision (see `[[mqtt-password-exposure]]` / §Known follow-up below).
- **Unexplained HA restart** 2026-07-15 21:45 (cause unknown — possible
  crash/OOM). Watch for recurrence; it is what exposed the `initial:` issue.
- Brain4/EV coordination for cheap-grid charging (§6 residual).
- Repair/replay Amber ranked interval start/end/duration semantics before any
  ranked policy promotion (§8.6).
- Restore the laundry gate or document dedicated-circuit commissioning before
  any new positive-current EV policy (§8.6).
- Repair and validate the existing isolated EV reserve-recovery shadow: Tesla
  authorization, departure/deadline contract, source/site coordination and a
  natural <=35% recovery episode remain missing (§8.6).
- Solar-spill toggle hysteresis (§9 residual).
- `buy_limit` double duty (§9).
- **Step 6a pricing-only shadow is safe, but the final promotion decision is
  `FAIL`** (§8.7). The exact fail-closed consumer diff is documented but still
  not applied. Recursively resolve and fail closed on the complete active include
  graph, and replace the synthetic fault renderer with proofs of the actual
  decision/reason/risk templates in a deterministic required regression context.
  One of 27 natural `BRIDGE_SHORT` Force Charge samples still loses `SHORT` if
  refill-start semantics are reused by bridge recovery, so whole-path Step 6a
  remains `NO-GO`. Keep v3 live.
- **Step 6b (ranked BUY) remains gated** on 6a *and* on its own unmet soak
  criterion — `ranked_zero_eligible_days` 0, needs >=1 (8 observed days).
- Seven audited Force Charge starts occurred 08:34–13:45 on 2026-07-22 (five
  bridge-shortfall, two pre-charge). Review with replay/scorecard evidence before
  changing bridge hysteresis; the external 14:36 legacy writer is already removed.
- **Paired-carry economics design v5 has passed; the pre-build direct volume
  screen is complete and sparse.** The
  original review (`paired-carry-shadow-design-review-20260805.md`) returned
  `FAIL` for v1 but found the first observed-cost evidence of later profitable
  price pairs (100/647 qualifying cheap-buy snapshots). The v2 re-review
  (`paired-carry-shadow-design-rereview-20260806.md`) verified all 16 original
  findings closed and accepted the architecture, then returned `FAIL` on 2 new
  P0 / 4 P1 / 5 P2 defects introduced by those fixes. The v3 re-review
  (`paired-carry-shadow-design-v3-rereview-20260806.md`) verified all 11 v2
  findings closed, then returned `FAIL` on gross-P90 solar reservation plus
  three bounded attribution/budget gaps. The v4 re-review
  (`paired-carry-shadow-design-v4-rereview-20260806.md`) verified all seven v3
  findings closed and returned `PASS_WITH_NOTES` on 0 P0 / 1 P1 / 3 P2 in the
  evidence plan. The v5 closeout
  (`paired-carry-shadow-design-v5-rereview-20260806.md`, `d6a74fa`) verified those
  findings closed and returned **PASS** with 0 P0 / 0 P1 / 2 non-blocking P2
  clarifications. The required pre-build screen in
  `paired-carry-grid-attributed-volume-screen-20260806.md` then corrected a
  ten-hour archive-time defect in the old 49/100 empirical result: the custom
  archive stores UTC-naive DATETIME values, not AEST. Correct UTC handling yields
  46/100 solar survivors over 6 days/2 clusters; 43 fastest contiguous proxy buy
  legs remain fully cheap, and two reach ≥3.95 kWh of direct grid-attributed
  charge. Both occur on 2026-07-29, so the retained 19.21-day sample contains one
  confirmable date/cluster and implies about 38 days to two distinct-date phase-A
  confirmations if the observed rate repeats. The 4 kWh lot is possible but
  sparse. Rich then authorised the offline engine/fixture/replay build. The
  initial result is in `paired-carry-engine-implementation-20260806.md`. The
  independent implementation review
  (`paired-carry-engine-implementation-review-20260807.md`, `7ca1403`) returned
  `PASS_WITH_NOTES` with 0 P0 / 2 P1 / 6 P2: scenario schedules did not reach
  physical propagation, and the Brisbane buy-day/anti-churn contract was not
  implemented. The bounded repair in
  `paired-carry-engine-review-fixes-20260807.md` closes both P1s, closes P2-6/7/8
  in code and explicitly accepts/labels P2-3/4/5 as observed-screen limits. All
  28 fixture groups now pass 161 assertions. The frozen replay remains 100 price
  / 44 freshness-correct solar / 43 fully-cheap / two-volume, with a lossless
  funnel; 44 is correct because the ad-hoc 46 omitted the 180-minute solar
  freshness gate. The required causal branch remains
  `insufficient_model_evidence` for five named gaps, including the future-fitted
  Step-3 profile. The engine is repository-only and awaits a short repair
  re-review. No package, helper, entity, state file, decision consumer or
  actuator exists; no script was published to the live box. The fixed lot,
  hard redesigned-bridge dependency and explicit deployment approval remain.

## 12. Known follow-up (security, not brain4 logic)

The zigbee2mqtt MQTT broker password (local-only `core-mosquitto`, "addons"
user) is committed in plaintext in git history
(`config/zigbee2mqtt/configuration_backup_v4.yaml` and several
`backups_pinned_audit/*/z2m_configuration.yaml*`), since the first commit. The
repo is private and it is a LAN-local credential, so risk is low. `.gitignore`
has been hardened and the tracked copy `git rm --cached`ed, but the credential
is **not rotated** and history is **not rewritten** — both need an explicit
decision.

## 13. Primary references

- `docs/SESSION_LOG_PROTOCOL.md`
- `docs/SESSION_SYNC_CHECKLIST.md`
- `docs/brain_v4/OPERATING_RUNBOOK.md`
- `docs/brain_v4/brain4.1-tranche-cost-basis-design.md`
- `docs/brain_v4/statistical-shadow-design.md`
- `docs/brain_v4/solar-sufficiency-shadow-design.md`
- `docs/brain_v4/ev-reserve-recovery-shadow-design.md`
- `docs/brain_v4/shadow-scorecard-design.md`
- `docs/brain_v4/step6a-replacement-minute-weighted-design.md`
- `docs/brain_v4/paired-carry-shadow-design-20260805.md`
- `docs/brain_v4/paired-carry-shadow-design-review-20260805.md`
- `docs/brain_v4/paired-carry-shadow-design-rereview-20260806.md`
- `docs/brain_v4/paired-carry-shadow-design-v3-rereview-20260806.md`
- `docs/brain_v4/paired-carry-shadow-design-v4-rereview-20260806.md`
- `docs/brain_v4/paired-carry-shadow-design-v5-rereview-20260806.md`
- `docs/brain_v4/paired-carry-grid-attributed-volume-screen-20260806.md`
- `docs/brain_v4/paired-carry-engine-implementation-20260806.md`
- `docs/brain_v4/paired-carry-engine-implementation-review-20260807.md`
- `docs/brain_v4/paired-carry-engine-review-fixes-20260807.md`
- `brain-handoff.md`
- Session logs: `/config/docs/session_logs/` (remote canonical),
  mirrored to `config/docs/session_logs/`
