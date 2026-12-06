# Session Log - Overnight Load Hardening (broken stats sensor -> Force Charge flapping)

- Timestamp: 2026-07-16 13:18:43 AEST. Host: SSH `ha`, HA REST API, recorder MariaDB.
- Scope: Follow-up health check found the brain flapping Force Charge <-> Self
  Use through the morning and grid-charging on phantom overnight shortfalls.

## Diagnosis (recorder-confirmed)
- HA container restarted 2026-07-15 21:45 AEST (cause unknown; not an operator
  action — only reloads were used).
- `sensor.brain4_house_load_mean_1h` (statistics, 1h mean of fox_home_load_power)
  went `unavailable` at 21:46 and never recovered (~13h dead; one unavailable
  row). Source fox_home_load_power was fine (7 bad / 7901 readings in 24h).
- `sensor.brain4_house_load_rolling_kw` therefore fell back to RAW INSTANTANEOUS
  load (spiky: 0.7 kW baseline, spikes to 3.7-4.2 kW).
- `sensor.brain4_overnight_required_kwh` = rolling_load x hours_until_dawn (~21h)
  amplified those spikes: swung ~5 -> 83.9 kWh (vs the true 7-day overnight
  average of 5.52 kWh — up to 15x over).
- Result: bridge_status flapped SHORT<->SURPLUS through the hysteresis band, and
  select.fox_work_mode flapped Force Charge<->Self Use 17x this morning (several
  sub-minute: 09:45, 09:50, 09:56), grid-charging at 9c on transient spikes.
  (Overnight 22:35->07:38 was genuinely calm because instant load is low/stable
  overnight — the flapping only started when morning load spikes began.)

## Fix
1. Immediate: `homeassistant.reload_all` (did not revive the stats sensor — it
   needs the 1h window — but that no longer matters after the hardening).
2. Durable, in `config/packages/brain4_shadow.yaml`:
   - `brain4_house_load_rolling_kw`: clamp the mean to [0.2, 3.0] kW; when the
     mean is unavailable, fall back to the 7-day overnight average RATE
     (house_overnight_energy_avg_7d_clamped / 10 ~= 0.55 kW), NEVER raw
     instantaneous load.
   - `brain4_overnight_required_kwh`: anchor the overnight LOAD term to the
     measured overnight energy (house_overnight_energy_avg_7d_clamped) scaled by
     night_frac = min(1, hours_until_dawn/10) — caps at a full night during the
     day, scales down late at night — instead of rolling_load x hours_until_dawn.
     EV (headroom-capped) and safety terms unchanged. New attribute
     overnight_energy_kwh replaces house_load_kwh.

## Validation (live, post reload)
- check_config valid; template reload clean; no brain4/template errors in log.
- rolling_load 0.549 kW (overnight-avg fallback; instant was 0.53 but decoupled).
- overnight_required 83.9 -> 6.99 kWh (5.49 energy x ~1 + 1.5 safety);
  overnight_gap +10.36 -> -33.11; bridge_status stable SURPLUS.
- Decision now Feed-in First (legit solar spill: battery 99%, 2.7 kW surplus,
  export 8c) — no longer phantom Force Charging.
- Day bridge_required 1.6 kWh (uses hardened rolling_load; unaffected).
- Stress property: with the stats sensor dead, rolling_load is now independent
  of instantaneous spikes, so a 4 kW spike can no longer balloon the projection.

## Note / correction
An earlier check this morning reported the morning as "calm / zero mode changes"
— that was correct only for the overnight window; the flapping started ~07:45
with morning load and was missed until this deeper look. Root cause was the
broken statistics sensor, now made irrelevant by the hardening.

## Follow-up
- `brain4_house_load_mean_1h` may revive within ~1h now (reloaded); the system
  no longer depends on it either way. If it stays dead, the statistics sensor
  config could be revisited, but it is no longer load-bearing.
- HA restarted unexpectedly at 21:45 on 15 Jul — worth watching for recurrence
  (possible crash/OOM/supervisor action).

## Files Touched
Remote/local: `config/packages/brain4_shadow.yaml`
(backup `.bak_pre_loadharden_20260716`). Plus this session log.

## Outcome
PASS.
