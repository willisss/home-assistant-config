# EV Amperage Modulation — Design

**Status (2026-07-24):** **E1–E3 and E5–E6 are LIVE.** E4a is complete; the clean
post-cutover capture/soak restarted on 23 Jul. See §7 for the phase table.

- **E1/E2 changed real behaviour** — the fused sensors now survive a stale source
  and `ev_charge_recommendation` consumes them. Together they closed a ~13-minute
  blind window on every plug-in and fixed a fail-open on unknown SoC.
- **E3 was promoted in E5** — `sensor.ev_shadow_target_amps` keeps its historic
  entity ID but is now the live control-law input to
  `sensor.ev_effective_charge_current`.
- **E5/E6 are amperage-only** — automation `1778531474733` writes only
  `number.eva_charge_current`; 0 A is pause. `switch.eva_charge` is neither
  controlled nor trusted.
- **Laundry interlock restored 2026-07-24** — every positive branch is capped at
  the site ceiling for `Idle`, `ev_low_charge_current` (6 A) for `Active`, and
  0 A for `Heavy`/invalid.
- **Site ceiling made dynamic 2026-07-28** — a dedicated 32A EV circuit was
  installed that day. The ceiling was a hardcoded 12 A "pending the dedicated
  electrical circuit"; per Rich, it now tracks `number.eva_charge_current`'s
  live reported `max` instead of any fixed literal (falls back to 12 A only if
  that attribute is genuinely missing). Two independent clamps enforce this —
  the control law in `ev_modulation_shadow.yaml` and the downstream consumer
  `sensor.ev_effective_charge_current` in `ev_charge_guard.yaml` — both read
  the live attribute fresh rather than one deriving from the other, so a bug
  in either can't silently raise the other's ceiling. Not yet proven under
  load at the higher range — 20 Jul's clean-stop/resume/no-oscillation proof
  only covers 0-15 A; see session log `20260728_144400_..._ev_32a_dynamic_ceiling.md`.

**Scope:** replaces *how* the EV charge rate is commanded. It does **not** change
Brain4's battery arbitrage, the bridge model, or the sell logic. It does interact
with the EV term in `brain4_overnight_required_kwh` (§8).

The branch-specific reserve policy is now specified separately in
`ev-reserve-recovery-shadow-design.md`: observe a persistent 35% -> 50% recovery
against ranked 21:00-06:00 prices before proposing any live policy change.

---

## 1. Why

Before E5, EV control was **binary**: `sensor.ev_effective_charge_current` emitted
either 0 or ~16 A (≈3.45 kW), and the apply automation attempted start/stop via
`switch.eva_charge`. The live controller is now 0–12 A modulation.

### 1.1 The real reason — 98% of solar surplus is below the single step

Measured over the retained 30 days (`sensor.pv_power_fox` vs `sensor.fox_load_power`,
the car's own draw excluded so the surplus is not self-cancelling):

| surplus level | kWh/day |
|---|---|
| 0.25 – 1.00 kW | 0.70 |
| 1.00 – 2.00 kW | 1.67 |
| 2.00 – 3.00 kW | 3.09 |
| 3.00 – 3.45 kW | 0.60 |
| **≥ 3.45 kW** | **0.09** |

**98% of solar-surplus energy sits BELOW the binary controller's one 3.45 kW step**
— an average of **6.05 kWh/day**. That leaves binary control with only bad options:

- **decline to charge** → ~6 kWh/day of free solar exported at the 5–9c feed-in rate
- **charge at full rate anyway** → the shortfall is drawn from the home battery:
  **6.68 kWh/day**, ≈ **$610/yr** at 25c replacement

Modulation takes *exactly* the surplus and incurs neither. This — not window
length — is the case for the whole project. It is also why
`input_number.ev_min_solar_surplus_kw` exists at 1.4 kW: it is a workaround for a
controller that cannot follow a curve, and it writes off the 0.25–2 kW bands
(2.4 kWh/day) as collateral.

### 1.2 Chatter is real but secondary — corrected 2026-07-20

An earlier version of this section led with chatter and implied it was the main
loss. **The 30-day data does not support that**, and the claim was generalised from
a single unusual day:

| | windows | energy | share |
|---|---|---|---|
| shorter than 15 min | 73 | 12.3 kWh | **4%** |
| 15 min or longer | 129 | 333.0 kWh | 96% |

Median opportunity window is **25 minutes** — comfortably long enough for the car
to wake, negotiate and ramp. So chatter costs ~4%, not the bulk.

It was still worth fixing, and it does bite hard on days when the price sits right
on the 6c line. On 2026-07-20 the authorisation windows were 10, 5, 5, 10, **1**
and **1** minutes, and the car took ~0.7 kWh of a possible ~5 kWh. A 1-minute
authorisation is physically unusable. That is the failure mode the runbook already
warns about (*"any bare price/SoC threshold will flap"*), and it was missed because
the decision lived in `sensor.ev_charge_recommendation`, a `.storage` UI helper
outside version control — since re-homed in E2.

### 1.3 Scale of the prize

Total opportunity is **11.1 kWh/day** (6.0 cheap grid + 5.1 solar) against a car
that drifts ~0.7 kWh/day on vampire load alone. Opportunity exceeds baseline need
by roughly **11×**, so the constraint is *capture*, never availability.

**Honest bound:** 11.1 kWh/day is a *ceiling*, not a saving. Realised benefit is
limited by what the car actually consumes (drift plus driving), which is not yet
characterised. The precisely-known quantity is the 6.05 kWh/day of sub-3.45 kW
surplus where the two control strategies genuinely differ.

---

## 2. Evidence — the live test (2026-07-20 15:48–15:58)

Commanded via `number.eva_charge_current`; **every step gated on measured
`sensor.fox_load_power`**, never on switch state.

| step | commanded | observed |
|---|---|---|
| A | **5 A** | held **exactly 5 A / ~1 kW for 3 min**; house 6.71 → 5.00 kW |
| B | **0 A** | draw → **0**; house → 0.93 kW (exact house-only baseline); session stayed alive (`teslamate_state` still `charging`) |
| C | **12 A** | **resumed in ~30 s** (10 A), full 12 A by 60 s, **no switch toggle** |

**Conclusions:**

1. **Amperage is a complete control surface.** The car honours a commanded
   setpoint within ~30 s and holds it.
2. **0 A is a usable pause,** not a stop — the session survives, so resume has
   **no wake/start latency**. This is what makes modulation viable.
3. **⚠️ `switch.eva_charge` is NOT trustworthy.** At baseline it read `off` while
   the car was demonstrably drawing 12 A, and flipped to `on` mid-test unbidden.
   It is optimistic/lagging state. **Control by amperage; verify by measured load.**

**1–4 A — CONFIRMED by Rich (2026-07-20).** 5 A was verified here against measured
house load; 1–4 A is confirmed by the owner from the car itself, and no further
validation is required. The usable commandable range is therefore **1–15 A**.

**Design consequence:** `MIN_AMPS = 1` (≈0.24 kW granularity, which is what makes
genuine solar-following possible rather than coarse stepping). It remains an
`input_number` rather than a constant so it can be raised without a code change if
the low end ever misbehaves in service, but it is not a pending question.

---

## 3. The real constraint: where the energy comes from

The Tesla is **house load**. In `Self Use` the FoxESS serves it **from the home
battery** (verified 17 Jul: at 5c with the bridge in SURPLUS the car quietly ate
the battery, which then refilled at ~17c). This is why `ev_protect` exists.

So a naive "always charge, just throttle" is wrong: any sustained draw in Self Use
is bought out of the arbitraged battery at ~25c replacement cost. At 5 A (~1.2 kW)
that is ~29 kWh/day.

**Charging is only cheap when it is not coming out of the battery:**

| condition | source | verdict |
|---|---|---|
| real PV surplus | solar | **free — charge at full rate** |
| brain in `Force Charge` | grid (inverter serves load from grid, battery not discharged) | **grid price — charge if price acceptable** |
| battery at/above spill SoC | surplus would export anyway | **charge at full rate** |
| `Self Use`, no surplus | **home battery** | **do not charge** (unless override, §5) |

This is the deferred "FoxESS/EV coordination" item. Modulation makes it tractable,
because we can now size the draw to the *available* surplus instead of choosing
between full-blast and nothing.

---

## 4. Proposed control law

Evaluate on a fixed cadence; emit a single integer `target_amps ∈ {0} ∪ [5..max]`.

```
1. eligibility (else 0):
     plugged (fresh — see §6) AND soc < target AND smart charging enabled
     AND soc/target known (unknown -> 0, fail closed)

2. overrides (charge at max — the ONLY case that may draw from the home battery):
     drive_need_unmet                     # see §5a — car cannot meet tomorrow's
                                          #   driving AND no cheaper source arrives
                                          #   in time. REPLACES the static 55% reserve.
     trip mode AND soc < target
     soc <= ev_hard_floor_soc             # anti-stranding safety net ONLY (low, ~20%)

3. budget_kw = the power available WITHOUT discharging the home battery:
     if pv_surplus_kw > 0:                 budget = pv_surplus_kw
     elif work_mode == 'Force Charge'
          and buy_now <= ev_grid_limit:    budget = max
     elif soc_batt >= solar_spill_soc:     budget = max
     elif buy_now <= ev_cheap_charge_price:budget = max     # accept the nibble when genuinely cheap
     else:                                 budget = 0

4. amps = clamp(round(budget_kw * 1000 / volts_per_amp), 0, max_amps)
   if amps < MIN_AMPS: amps = 0            # below the car's usable floor

5. write policy (§4.1)
```

`pv_surplus_kw` must come from a **measured** surplus, not a forecast — reuse
`sensor.brain4_solar_surplus_power_kw`, but note it currently reads
`fox_home_load_power` and so inherits the +276 W bias (CURRENT_STATE §5.2); repoint
it to `fox_load_power` as part of this work.

### 4.1 Write policy — do not hammer the car

Modulation must not become a new kind of chatter. Rules:

- **Evaluate** every 60 s.
- **Write only if** `|new − current| >= 2 A`, or the value crosses to/from 0.
- **Minimum dwell** of 120 s between writes.
- Never write while `binary_sensor.teslamate_running` is off (stale-feed guard).

Rationale: Tesla rate-limits its API, and each write keeps the car awake (vampire
drain). A 1 A deadband would oscillate on PV noise; 2 A ≈ 0.5 kW is well inside the
useful resolution.

### 4.2 Calibrate amps→kW closed-loop, do not assume voltage

Observed charger voltage has ranged 197–240 V, and TeslaMate reports
`charger_power` rounded to whole kW, so an assumed constant will drift.
`sensor.eva_teslamate_charger_voltage` is now exposed for live diagnostics and
for the read-only Fox-to-car drop shadow, but it does not replace load-delta
calibration: MQTT update timing and per-phase reporting still need a natural
charge canary. Derive
`volts_per_amp` from the **measured** house-load delta across a known amperage
change (the test gave 12 A ↔ 3.0 kW and 5 A ↔ 1.0 kW), expose it as an
`input_number`, and re-derive opportunistically. Fail toward a conservative
(higher) volts-per-amp so the commanded draw under-shoots the budget.

---

## 5a. Charging priority ladder (Rich, 2026-07-22) — and why rung 3 must change

The intended policy, in strict preference order:

1. **Solar surplus** — charge on it, modulated to what is genuinely spare.
2. **Very cheap grid** (≤ `ev_cheap_charge_price`, 6c) — top up.
3. **Home battery** — *only if the charge is REALLY needed for the next day's
   driving* and neither solar nor cheap grid will arrive before it is needed.

Rungs 1 and 2 are already the §4 law. **Rung 3 is currently WRONG:** the override
fires on `soc <= ev_minimum_reserve_soc` (**55%**), a static SoC threshold that has
nothing to do with driving need. It taps the arbitraged battery at ~25c
replacement whenever the car is below 55%, regardless of whether the car actually
needs the range.

**Today (2026-07-22) is the worked example.** Car home and plugged at **55% SoC =
226 km range**, against an `ev_weekly_km_safety_buffer` of **75 km**. The car has
**3× the range it needs for tomorrow**, yet the 55% reserve would authorise
charging it from the home battery on a poor-solar evening. Under the correct policy
it needs **nothing** tonight — wait for tomorrow's solar.

### Expressing "really needed for the next day's driving"

The signals already exist:

| signal | entity | today |
|---|---|---|
| current range | `sensor.eva_battery_range` | 226 km |
| routine buffer | `input_number.ev_weekly_km_safety_buffer` | 75 km |
| energy/km | `input_number.ev_energy_per_km_estimate` | 0.17 kWh/km |
| known trip | `input_boolean.ev_calendar_trip_detected` / `ev_trip_mode` | off |
| pack size | `input_number.ev_battery_capacity_estimate` | 70 kWh |

```
required_range_km = ev_weekly_km_safety_buffer + known_trip_km
drive_need_unmet  = eva_battery_range < required_range_km
                    AND expected cheap/solar kWh before departure < the shortfall
```

Only when `drive_need_unmet` is true does the law fall through to charging from the
home battery — and even then it should prefer to wait if a solar day or a cheap
window is forecast before the car is next needed.

### Two floors, not one

- **`ev_hard_floor_soc`** (new, ~20%) — a genuine anti-stranding safety net. Charge
  from anything, any price, below this. Keep it low.
- **`drive_need_unmet`** (above) — replaces the *high* 55% reserve as the trigger
  for tapping the battery.

`ev_minimum_reserve_soc` (55%) is retired as a charge trigger. It was a proxy for
"needs charge" that fires far too eagerly — 55% is 226 km on this car.

### Interaction with Phase C (overnight reservation)

This is also the fix for the overnight EV reservation. Today the brain reserves
~17 kWh of home battery for a 55%→80% charge the guard will not deliver overnight —
**and that the car does not even need** (226 km range). Once rung 3 is driving-need
gated, the reservation collapses to the *real* shortfall (zero, most days), which
is what makes Phase C honest. **Still sequence B→C→(this) as already documented;**
this refines what C computes, it does not unblock it early.

---

## 5. Corrected policy boundaries

The earlier text in this section said to keep 55% as the anti-stranding floor.
That contradicted §5a, which correctly showed that 55% is a high, static proxy
for driving need. The contradiction was resolved in the 2026-07-23 readiness
audit:

- the **live** controller still uses `ev_minimum_reserve_soc = 55%`; that is a
  known incumbent behaviour, not the intended future policy;
- the proposed recovery shadow enters at 35%, targets 50%, and retains a
  separate low emergency floor near 20%;
- trip mode continues to own the explicit trip target, normally 100%;
- `ev_smart_target_soc = 80%` remains the ordinary solar/very-cheap opportunity
  target, not the reserve-recovery target; and
- laundry-circuit de-rating is still required until the ordered dedicated
  circuit is commissioned.

The last point was a live gap on 2026-07-23: E5 delivered 12 A under
`OVERRIDE_below_reserve` while the laundry state was `Heavy`. It was repaired on
2026-07-24. The promoted law now checks laundry before every override/source:
`Idle` permits up to 12 A, `Active` caps at
`input_number.ev_low_charge_current` (normally 6 A), and `Heavy`/invalid fails
closed to 0 A. Do not remove this gate until the dedicated circuit is documented
as commissioned.

---

## 6. Defects to fix as part of this

**1. Plug-in staleness — a ~13-minute blind window on every plug-in.**
Observed 2026-07-20: the car **auto-starts charging when plugged in** (Tesla
default). TeslaMate saw `plugged_in: on` + `state: charging` at 15:45, but
`binary_sensor.eva_charge_cable` (tesla_fleet) stayed **stale at `off`** until
~15:58, so `binary_sensor.ev_plugged_fused` also read `off` and the guard reported
"Plug in when convenient" while the car pulled 3 kW.

Root cause: the fusion falls back to TeslaMate only when fleet is
`unknown`/`unavailable`. **A stale-but-valid `off` passes straight through.**

Fix: when the two sources **disagree**, prefer the **fresher** one (compare
`last_changed`/`last_reported` age) rather than unconditionally preferring fleet.
Same treatment for `ev_soc_fused`. Cost today was trivial (~0.15 kWh at 12c) but a
plug-in during the 37c peak is ~24c per event, uncontrolled.

**2. `sensor.ev_recommended_charge_current` emits 16 A** while
`number.eva_charge_current` currently reports `max: 15`. The apply automation
clamps to 15, so it is currently harmless — but the max has read 15, 16 and 32 at
different times, so **read `max` from the entity at runtime**, never hardcode.

**3. The decision lives in `.storage`.** **FIVE** helpers are UI-created template
entities, invisible to git and to any grep over `packages/`:
`ev_charge_recommendation`, `ev_charge_reason`, `ev_recommended_charge_current`,
`ev_smart_target_soc`, `ev_smart_expected_topup_kwh`. Map them via
`core.entity_registry` → `config_entry_id`, not by slug-grep.

`ev_charge_recommendation` was re-homed in E2 (2026-07-20) because its logic had to
change. `ev_smart_expected_topup_kwh` followed on 2026-07-23 after its
self-latching compatibility feedback was proven in an isolated shadow. Three
helpers still live in `.storage` — re-home them in **E2b** for hygiene; there is
no urgency, since consumers reference them by entity_id.

**Migration recipe that worked** (single entity, no ghost, no `_2` suffix):
back up `.storage` (it is not in git) → `DELETE /api/config/config_entries/entry/<id>`
→ wait for `.storage` to flush and confirm the registry row is gone → deploy the
package sensor with the canonical name → reload. Deleting the config entry removes
its registry row automatically, so the package version claims the canonical
entity_id. During the gap the entity is absent and `ev_effective_charge_current`
falls to 0 — the safe direction.

**5. Unknown SoC was a fail-OPEN** (found during E2 parity testing).
`states('sensor.eva_battery_level')|float(0)` turned an unknown SoC into 0, which
is `<= ev_minimum_reserve_soc` (55), selecting **"Charge - below reserve" — charge
at any price**. All 12 `eva_*` entities go `unknown` whenever the car sleeps, so
this was reachable in normal operation. Fixed in E2: `soc_known` is now tested
explicitly and fails closed to "Hold - SoC unknown". Verified by injection at a
live price of **0.35**.

**4. `sensor.brain4_solar_surplus_power_kw` inherits the +276 W bias** — repoint to
`fox_load_power` (CURRENT_STATE §5.2).

---

## 7. Phasing

| phase | change | risk |
|---|---|---|
| **E1** | Freshness-aware fusion for `ev_plugged_fused` / `ev_soc_fused` (§6.1) — **DONE 2026-07-20** | low, independent |
| **E2** | Re-home `ev_charge_recommendation` into a package **and repoint it at the fused sensors** — **DONE 2026-07-20** | low-medium |
| **E2b** | Re-home remaining `.storage` helpers for version-control hygiene — **PARTIAL 2026-07-23:** expected top-up moved; three remain | low, no urgency |

> **⚠️ E1 AND E2 ARE COUPLED — E1 ALONE DOES NOT FIX THE BLIND WINDOW.**
> Proven by fault injection on 2026-07-20 immediately after E1 shipped: injecting
> the exact 15:45 condition (fleet stale `off`, TeslaMate `on`) correctly produced
> `ev_plugged_fused = on` with `source=teslamate_disagreement` — **and the guard
> still reported "Plug in when convenient"**, because `sensor.ev_charge_recommendation`
> reads `binary_sensor.eva_charge_cable`, `device_tracker.eva_location` and
> `sensor.eva_battery_level` **raw**, never the fused sensors. E1 makes the fused
> signals trustworthy; **E2 is what makes anything actually consume them.** Ship
> both before claiming the plug-in gap is closed.
| **E3** | Shadow the control law: emit `sensor.ev_shadow_target_amps` — **DONE 2026-07-20; promoted unchanged in E5** | none |
| **E4a** | **Opportunity sizing — DONE 2026-07-20.** 11.1 kWh/day available; 98% of solar surplus below the single step; chatter only 4% (see §1) | none |
| **E4b** | Clean capture/soak — **RESTARTED 2026-07-23.** The cutover/voltage-drop day is contaminated; use later completed days | none |
| **E5** | `ev_effective_charge_current` emits the modulated value; apply automation writes amperage only — **LIVE 2026-07-23** | medium |
| **E6** | Retire switch-based start/stop from the apply automation — **LIVE 2026-07-23** | low |
| **E7** | Isolated 35% -> 50% ranked reserve-recovery shadow — **DESIGNED, NOT DEPLOYED** | none while isolated |

**E1 and E2 are worth doing regardless** of whether modulation ships.

---

## 7a. E5/E6 — live actuation

E3 produced a correct *decision*. E5 is about *delivering* it. Three live incidents
on 2026-07-20 defined what this has to get right.

### 7a.1 Trigger on the event, not on a timer

**Observed:** at 17:04 the car was plugged in and auto-started at 15 A. The guard
decided 0 A immediately and correctly — but the car kept drawing until **17:15:00**,
when the apply automation's `/15` time-pattern finally fired. **11 minutes at 3 kW
out of the home battery**, ≈14c, purely from trigger latency.

Root cause: the automation triggers on a *state change* of
`sensor.ev_effective_charge_current`, which was already `0` and stayed `0` — so
nothing changed and nothing fired. **A sensor that is already at the safe value
generates no event when the world becomes unsafe.**

Implemented triggers:

- `binary_sensor.ev_plugged_fused` → any change
- `binary_sensor.ev_drawing_power` → `off` → `on` (the car drawing when we did not ask)
- `sensor.ev_effective_charge_current` → any change (existing)
- `number.eva_charge_current` → any setpoint reset/renegotiation
- `binary_sensor.teslamate_running` → recovery
- time pattern `/5` as a backstop (tightened from `/15`)

**Design rule:** any state that can become unsafe without our action needs its own
trigger. Do not rely on the controller's own output changing.

### 7a.2 Write policy — unchanged from §4.1, plus a divergence guard

The live writer is serialized (`mode: single`) and clamps the target again at
12 A. It writes on `|Δ| >= 2 A`, a 0-crossing, unexpected measured draw while the
target is 0 A, or measured divergence above 2 A while current is flowing. The
event-driven triggers handle unsafe transitions immediately; `/5` is the bounded
re-issue backstop.

- **Divergence guard.** If commanded and TeslaMate actual current disagree by
  more than 2 A while current is flowing, log and re-issue on the bounded
  backstop. The car silently ignoring a write is a known risk.
- **Never write while `binary_sensor.teslamate_running` is off** — retained-MQTT
  staleness guard.

### 7a.3 Retire the switch (E6)

`switch.eva_charge` is not to be used for control **or** verification. It read
`off` while the car drew 12 A and flipped to `on` unbidden. Since 0 A is a proven
clean pause that keeps the session alive, the switch has no remaining role.

Retired from the apply automation on 2026-07-23. The entity may still exist and
display a state, but it has no control or verification role.

### 7a.4 Open — unplug safeguard (Rich's proposal)

Set 0 A when the cable is removed, so the car's auto-start on next plug-in draws
nothing until the controller raises it. Genuine defence in depth: it holds even if
HA is down, which no trigger can.

**Not adopted.** The live writer acts on the fused plug-on event but deliberately
does not command an unplugged/away car. Persistence is now disproven in normal
operation: at 14:27 on cutover day the inactive Tesla request renegotiated back to
16 A after unplug. The plug-on event must therefore perform the clamp.

Two implications remain:

1. **Persistence cannot be relied on.** On 2026-07-20 `charge_current_request` moved on its
   own around the plug cycle: 15 → **16** at unplug (16:59), 16 → **15** at replug
   (17:04), with nothing commanding either. The car renegotiates around plug
   events; the 2026-07-23 unplug again reset the request to 16 A. A commanded 0
   therefore must not be assumed to survive unplug/replug.
2. **It inverts the fail direction.** Today the car charges unless stopped; with a
   0 A default it never charges unless commanded. During a prolonged HA outage the
   55% reserve backstop is also gone, so the car would simply drain. Not acute
   (~weeks at vampire rates) but it is a real change in failure behaviour and
   should be a conscious choice.

Away-from-home AC charging was investigated as a third objection and **dismissed**:
all 7 apparent "away charging" samples in the retained data were
`device_tracker.eva_location` staleness while the car was demonstrably at home.

### 7a.5 Open — location has no fused equivalent

`device_tracker.eva_location` suffers the **same staleness as the cable sensor** —
on 2026-07-20 it read `not_home` while the car sat in the driveway charging. E2
repointed the recommendation's cable and SoC to fused sensors; **location was not
repointed because no fused version exists**, so `"Away"` can still be wrong.

Note the deliberate constraint: lat/long/geofence were **intentionally not wired**
from TeslaMate (no arbitrage value, and it is the sensitive data on the
exposed-credential broker — see [[mqtt-password-exposure]]). So a fused location
must be built from something coarser than GPS. Options, in preference order:

1. Infer presence from `binary_sensor.ev_plugged_fused` — if the cable is in, the
   car is home by definition. Cheapest and needs no new data.
2. TeslaMate's `geofence` topic, if it can be exposed without lat/long.
3. Accept the staleness and rely on the plug signal alone as the gate.

Option 1 makes `at_home` redundant rather than fixing it, which is probably the
right answer: **the cable being connected is the only presence fact the controller
actually needs.**

---

## 8. Interaction with the overnight EV reservation (Phase C)

`brain4_overnight_required_kwh` currently reserves 8–9.5 kWh for an EV charge the
guard will not deliver overnight (CURRENT_STATE §5.1). Today that reservation is
**unpredictable**, because what the guard actually delivers depends on how the
price happens to chatter across 6c.

After E5 the controller is deterministic, so the reservation can be computed from
**what the controller will actually do** over the window given the forecast price
and solar curves — rather than from a static 33.6 kWh figure capped at headroom.

E5 is now complete, but **do not fix Phase C before Phase B is validated and at
least one clean post-cutover EV day is captured.** The earlier compensating-error
warning still applies.

---

## 9. Verification plan

- **Never verify by `switch.eva_charge`.** Gate on measured `fox_load_power` delta
  and `eva_teslamate_charger_actual_current`; record
  `eva_teslamate_charger_voltage`, `fox_rvolt` and
  `ev_circuit_voltage_drop_shadow` at the same time.
- Expose `commanded_amps` vs `actual_amps` as attributes so drift is visible; alert
  if they disagree for >3 min while eligible.
- Staleness guard on any file/feed-backed sensor, as done for `sensor.brain4_ledger`.
- Replay harness (E4) must report: kWh delivered, average c/kWh, kWh sourced from
  battery vs solar vs grid, and number of writes to the car per day.
- Success criteria: **≥90% of cheap/solar energy captured** (vs ~14% today —
  0.7 kWh of ~5 kWh), **<40 writes/day** to the car, and **zero** kWh charged from
  the home battery in Self Use without an override.

---

## 10. Open questions

1. **Minimum commandable amperage.** 5 A proven; 1–4 A untested. Determines whether
   the low end of the modulation range is usable. Test the same way (command, hold
   3 min, confirm via measured house load).
2. **Does the car re-derate on its own?** The test held 5 A for 3 min; unknown over
   30+ min or across a sleep cycle.
3. **Scheduled charging on the car.** Not yet checked in the Tesla app. If set, it
   may override or interact with commanded amperage — the 14:00 attempt failed on an
   awake car for reasons still unexplained.
4. **Three-phase?** Observed 197–240 V and 12 A ↔ 3 kW suggests single phase, but
   this has not been confirmed from the hardware.

---

## 11. References

- Test evidence: session log `20260720_*__ev_amperage_modulation_test.md`
- Bias and consumer map: `CURRENT_STATE.md` §5.2
- Overnight model and Phase B/C: `CURRENT_STATE.md` §5.1
- Traps: `OPERATING_RUNBOOK.md`
