# Session Log - Brain4 Phantom-Load, Cost-Basis Anchor, and Pre-Charge Patches

- Timestamp: 2026-07-15 09:26:23 AEST
- Host/context: Local Mac (Claude Code) with SSH to `ha` + HA long-lived token (REST API) + read-only MariaDB recorder access (core-mariadb, brain4_recorder_db_password).
- Scope: Second patch round from the Brain4 review. Deploy fixes 2-5: EV cable gate, hot-water overnight exclusion, cost-basis anchor cap, cloudy-day pre-charge branch, plus tuning (solar haircut 35→25%, battery friction 0→0.03 AUD/kWh). Recorder-DB evidence quantified each defect first.

## Evidence Base (MariaDB recorder, queried 2026-07-14/15)

- Peak-window (16:00-21:00) grid imports by month: Feb 85.1, Mar 52.2, Apr 24.1,
  May 77.6, Jun 138.6, Jul-to-14th 55.6 kWh. Peak effective cost ~27c vs ~6c
  off-peak → June waste ≈ $29.
- EV charge cable disconnected 477 h vs connected 187 h over the last 30 days
  (~72% unplugged) while `sensor.arb_ev_forecast_kwh` (33.6) was still counted
  in bridge/overnight required whenever smart-charging was enabled.
- Cost-basis anchor churn: `input_number.brain4_stored_cost_total` jumped >$1 on
  12 of the last 28 days (max 12 jumps on 2026-06-27) — FoxESS lifetime counters
  (3,003 charged / 3,707 discharged kWh) guarantee costed-energy drift >12 kWh
  within days, forcing constant re-anchors at min(recent, 7d) import averages
  (~15c) despite predominantly solar charging.
- Sell-bar counterfactual (hourly feed-in mean vs bar, SoC≥50): 8 sellable hours
  in Feb-mid-Jul under the live $0.2175 bar vs 20-45 h/month under a ~$0.12 bar.
- Work-mode flapping baseline: 21-59 changes/day (avg ~37) over the last 2 weeks.

## Changes Deployed

`/config/packages/brain4_shadow.yaml` (backup: `.bak_pre_patch2_20260714_193500`):
1. EV cable gate: `Brain4 Bridge Required kWh` (state + ev_counted_kwh +
   ev_excluded_reason attrs) and `Brain4 Overnight Required kWh` now require
   `binary_sensor.eva_charge_cable == on` before counting EV demand. New
   excluded-reason value `ev_cable_disconnected`.
2. Hot water excluded from `Brain4 Overnight Required kWh` — the
   hot_water_control_mains_window automation keeps HW mains off outside
   daytime windows, so overnight HW demand is physically impossible.
3. New `input_number.brain4_precharge_price_limit` (init 0.10) and a new
   final-priority Decision/Reason branch: Force Charge (`PRE_CHARGE_OVERNIGHT`)
   when `overnight_gap > min_energy_delta` AND `soc < 98` AND
   `buy_now <= precharge_limit` — fills the 85-98% headroom cheaply ahead of
   short evenings instead of leaving trade_target_soc as a hard cap.

`/config/packages/brain4_economics.yaml` (backup: `.bak_pre_patch2_20260714_193500`):
4. New `input_number.brain4_anchor_basis_cap` (init 0.08); cost-basis re-anchor
   `default_basis` is now capped at this value in every branch. Rationale: the
   battery is predominantly solar-charged (marginal cost = forgone feed-in,
   3-8c); import-average anchors systematically overpriced stored energy and
   pushed the sell bar to ~21.75c.

Tuning (via API):
- `brain4_solar_haircut_pct` 35 → 25
- `brain4_battery_friction_aud_per_kwh` 0 → 0.03
- One-shot `brain4_cost_basis_reanchor_request` to apply the capped anchor.

## Validation Evidence

- `check_config` → valid, no errors/warnings (run before reload).
- Reloads: input_number, template, automation — all succeeded.
- New helpers live: precharge_price_limit=0.1, anchor_basis_cap=0.08,
  haircut=25, friction=0.03.
- Immediate sensor proof (cable disconnected at the time):
  - `ev_excluded_reason = ev_cable_disconnected`, `ev_counted_kwh = 0.0`
  - `Brain4 Overnight Required` = 11.05 kWh (house load + safety only; HW/EV gone)
  - `bridge_status = SURPLUS` (same evening-state was falsely SHORT pre-patch)
  - `Brain4 Decision = Self Use`, `Reason = SELF_USE buy=0.11 ... bridge=SURPLUS`
- Re-anchor confirmed ~1 min after request: `cost_basis_per_kwh = 0.08`,
  `required_profitable_sell_price = 0.1509` (= 0.08/0.88 + 0.03 friction
  + 0.03 spread), stored_cost_total = 3.0 over 37.498 kWh.
- No brain4/template errors or warnings in /config/home-assistant.log.

## Deployment note

The package uploads occurred 2026-07-14 ~19:35 AEST but activation (reloads)
was deliberately held for explicit user approval, given this was live
battery-control logic; approval received and applied 2026-07-15 ~09:20 AEST.
The patches were inert-on-disk overnight (validated by check_config; the
running system continued on the previous template definitions).

## Post-change verification plan (next few days)

- `select.fox_work_mode` changes/day should drop from ~37 avg to <15.
- Zero Force Charge events with import price > buy_limit (0.20) —
  `BRIDGE_SHORT_BLOCKED_PRICE` reason string will show blocked instances.
- Evening `bridge_status` should read SURPLUS/COVERED on normal days with the
  car unplugged; SHORT only with genuine deficits.
- First `SELL_SHADOW`/`Force Discharge` at ≥ $0.151 export — forecast slots at
  $0.24-0.30 existed for 2026-07-15 evening at time of writing.
- Re-run the recorder queries in
  `docs/session_logs/20260714_190405_aest__session_log__brain4_bridge_price_gate_and_soc_hysteresis_fix.md`
  as the post-change comparison.

## Files Touched

Remote: `/config/packages/brain4_shadow.yaml`, `/config/packages/brain4_economics.yaml`
(+ .bak_pre_patch2 backups for both).
Local repo: same two files via sync-ha-down.sh, this session log, and
docs/brain_v4/CURRENT_STATE.md update.

## Outcome

PASS

## Next Actions

- QLD plan comparison (free-import-window / fixed-FiT) in progress — Solar
  Sharer Offer (mandated from 2026-07-01, 11:00-14:00 free, 24 kWh/day cap)
  and OVO Free 4 / GloBird FOUR4FREE are the leading candidates; household
  import profile (150-200 kWh/mo of freely-shiftable battery/EV charging)
  suits a free-window plan strongly in winter.
- User decision still pending on MQTT credential rotation (2026-07-14 finding).
