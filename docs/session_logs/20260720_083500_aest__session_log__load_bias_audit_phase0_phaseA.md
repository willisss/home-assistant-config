# Session Log — Load-Sensor Bias Audit; Phase 0 + Phase A Deployed

**Timestamp:** 2026-07-20 08:35:00 AEST
**Run type:** interactive (Rich present).
**Scope:** full re-audit of the brain against the newly-found `fox_invbatpower`
bias; deployed Phase 0 (shadow night window) and Phase A (repoint the load chain
to the native sensor). Phases B/C/D not started.

## Why this session happened

The 19 Jul session concluded the overnight load term was "understated ~2x" and
deployed a shadow model. **That conclusion was wrong.** It was derived from
`sensor.fox_home_load_power`, which is itself biased, and the shadow was then
"validated" against the same sensor it was built from — agreeing to 0.6% while
both were wrong. This session re-derived everything from physical truth.

## Phase 1 — the bias, quantified

Measured against **SoC drawdown** (physical truth), 8 clean deep-night windows
(00:00–06:00, no charging, no PV):

| sensor | error vs SoC | note |
|---|---|---|
| `fox_invbatpower` | **+276 W** (median; 244–331) | root cause, constant offset |
| `fox_home_load_power` | **+273 W** | template `pv + grid + invbatpower` |
| `fox_load_power` | **+87 W** | native register |
| `fox_load_energy_today` | matches SoC 6/6 nights | native energy meter |

The tight range across 8 nights confirms a constant offset, not noise. Over a
13.4 h night the template's bias is **3.7 kWh of phantom load**.

This is the phantom-discharge bias documented 15 Jul, which explicitly warned
"any other consumer of them still inherits the bias". `fox_home_load_power` is
such a consumer and was missed then.

## Phase 2 — consumer map

| chain | direction | disposition |
|---|---|---|
| `mean_1h` → `rolling_kw` → `bridge_required_kwh` (DAY bridge) | over-states need by 0.27 kW × hrs-to-refill | **FIXED (Phase A)** |
| `fast_soc_kwh` → `battery_soc_kwh` → `usable_battery_kwh` | under-states available, ≤0.75 kWh worst case, typ. 0.06 | open, low priority |
| `solar_surplus_power_kw` → EV solar-follow | under-states surplus | open, conservative |
| `solar_spill_recommended` | under-states spare | open, conservative |

**Both decision-critical chains pushed the same way: the battery looks shorter
than it is → buys.** Cost basis and the tranche ledger are SoC-derived, unaffected.

**⚠️ The first consumer grep silently returned EMPTY** due to a shell-quoting bug
in how the package list was expanded, and nearly produced the conclusion "nothing
consumes this". Caught by re-running with a sanity check that the grep could find
the *definition* it was searching near. Same family as the earlier
`/config/home-assistant.log` grep that returned empty because the file does not
exist. **A negative grep result is only evidence if the grep is proven able to
find a positive.**

## Phase 3 — corrected picture of the overnight model

True sunset→sunrise load is **8.0–8.4 kWh** (utility meter `last_period` 8.0;
profile-derived 8.4). The model uses **5.5 kWh**.

The night tariff runs sunset→sunrise (17:11→06:36) and **does include the evening
peak** — the 19 Jul claim that it excluded the peak was wrong, corrected from
`select.house_energy` transition history.

The real defect is a flat rate against a strongly front-loaded profile
(1.45 kW at 17:00–18:00 → 0.86 kW at 21:00 → 0.38 kW after midnight), so the
error **changes sign**:

- early evening: **understates ~2–3 kWh**
- after 21:00: **overstates ~1.5 kWh**

Financial: evening grid charging 22.2 kWh / **$6.02 over 14 days** (~$157/yr).
19 Jul bought 7.95 kWh where ~2 kWh sufficed (~$1.00). The **early-evening
understatement is the more dangerous half** — failure to pre-provision before a
heavy evening means hitting the floor and importing at the 33–38c peak.

Ordering constraint (fix load model before EV term) **survives, for a corrected
reason**: late evening both errors inflate so removing the EV phantom is safe;
early evening the phantom partly offsets a genuine understatement.

## Deployed

**Phase A — repoint the load chain.** `brain4_house_load_mean_1h`'s `entity_id`:
`sensor.fox_home_load_power` → `sensor.fox_load_power`. Fixes the DAY bridge and
everything downstream of `rolling_kw`. Replacement reliability (7 d): 19,380
samples, 0.13% bad, 30 s median cadence, statistics to 2025-12-22, 24/24 hours
covered. Existing fallback in `rolling_kw` (7-day overnight RATE, never raw
instantaneous) still applies if it goes unavailable.

Also repointed `brain4_load_profile.py`'s `LOAD_SENSOR` to the native sensor.

**Phase 0 — shadow night window.** The shadow used to pass
`brain4_hours_until_dawn`, which after sunrise becomes ~23.7 h (next_rising is
TOMORROW), so it integrated a whole day+night and published **28.4 kWh** as an
"overnight" figure. The window is now derived from `sun.sun` via two new template
sensors and passed explicitly as `--hours` + `--start-offset-h`.

Note the live model is accidentally immune to this because `night_frac =
min(hrs/10, 1)` caps at 1 — **the very cap flagged as a defect is what protects it
in daylight.** Any replacement must handle the daylight case explicitly.

## Two bugs hit *during* implementation (both now runbook traps)

**1. Folded-scalar Jinja killed the sensor silently.** The night-window logic was
first written inline as a multi-line `{% if %}`/`{% elif %}` block in the folded
(`>-`) `command:` scalar. In a YAML **folded** scalar, lines indented MORE than the
first keep their newlines rather than folding to spaces — so the rendered command
carried embedded newlines and the `command_line` sensor produced **nothing**:
entity registered on the platform, zero attributes, no log line, never updated.
Rendering via `/api/template` did **not** show it (that endpoint strips) and the
command ran perfectly by hand. Fixed by moving the logic into template sensors
(`brain4_night_window_hours` / `_offset_h`) and keeping the command to a single
line — which also makes the window observable in the UI.

**2. A plausible default hid a startup race.** With the logic moved out, the first
reload still produced a wrong number: `command_line` fired before the new template
sensors had values, and `| float(12)` / `| float(0)` silently supplied a
believable 12 h window. The sensor published a confidently wrong figure for a full
15-minute `scan_interval`. Fixed with impossible sentinels (`-1`, which the script
rejects loudly) plus an `availability:` template so the command does not run until
both inputs are real.

Both are the same lesson as the 17 Jul `shell_command` whitespace trap: **keep
command scalars trivial, and make fallbacks fail loud rather than plausible.**

## Verification

- `check_config` → `[]` before each reload; three reloads total.
- Standing check `grep -c "set ev_protect ="` = **2** (twin templates in sync).
- Post-deploy: nothing in the brain `unavailable`/`unknown`.
- Decision chain untouched: Self Use, write_gate True, data_fresh True,
  bridge SURPLUS, ledger healthy (`ledger_age` 4.2 min, tranche_count 2).
- Shadow now: `overnight_load` **9.692 kWh**, source `fox_load_power`,
  hours 14.377, start_offset 8.814, start_hour 17.214 (sunset).
- **Independent cross-check:** 9.692 − (87 W × 14.377 h = 1.25) ≈ **8.44 kWh**
  vs the utility meter's `last_period` **8.0 kWh**. Agreement from two unrelated
  sources — the check the 19 Jul work failed to do.

## Next (not started)

- **Phase B:** replace the live sawtooth-mean load term with the profile.
  Watch `load_understated_by_kwh` across 2–3 evenings first, especially 17:00–19:00.
- **Phase C:** EV phantom reserve — only count demand the guard will actually
  deliver. **After** Phase B.
- **Phase D (low priority):** bias-correct `fast_soc_kwh`.
- Still unresolved for any cutover: EV draw is inside the profile while
  `ev_counted_kwh` adds it separately → double-count. Resolve with Phase C.
