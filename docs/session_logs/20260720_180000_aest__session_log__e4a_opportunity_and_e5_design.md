# Session Log — E4a Opportunity Sizing; Design Justification Corrected; E5 Actuation Designed

**Timestamp:** 2026-07-20 18:00:00 AEST
**Run type:** interactive (Rich present).
**Scope:** read-only analysis + documentation. **No system changes.**

## E4a — opportunity sizing (read-only, 30-day window)

Sizes the *ceiling* the controller is chasing. Deliberately does not model plug
state: the trustworthy fused plug signal is only 2.9 days old, so capture cannot be
measured yet (that is E4b, ~27 Jul).

**Total opportunity: 11.1 kWh/day** — 6.0 cheap grid (≤6c) + 5.1 solar surplus —
against a car drifting ~0.7 kWh/day on vampire load. Roughly **11× more
opportunity than baseline need**, so the binding constraint is capture, never
availability.

## ⚠️ The analysis REFUTED the justification I had written

The design doc led with chatter as the main loss. **The 30-day data does not
support that:**

| | windows | energy | share |
|---|---|---|---|
| shorter than 15 min | 73 | 12.3 kWh | **4%** |
| 15 min or longer | 129 | 333.0 kWh | 96% |

Median opportunity window is **25 minutes** — long enough for the car to wake and
ramp. I had generalised from 2026-07-20, an unusual day where the price sat right
on the 6c line and produced 1-minute windows. Chatter costs ~4%, not the bulk.

## The real justification — 98% of solar surplus is below the single step

| surplus level | kWh/day |
|---|---|
| 0.25 – 1.00 kW | 0.70 |
| 1.00 – 2.00 kW | 1.67 |
| 2.00 – 3.00 kW | 3.09 |
| 3.00 – 3.45 kW | 0.60 |
| **≥ 3.45 kW** | **0.09** |

**98% of solar-surplus energy sits below the binary controller's one 3.45 kW step**
(6.05 kWh/day). Binary control therefore has only bad options:

- decline → ~6 kWh/day of free solar exported at 5–9c feed-in
- charge at full rate → shortfall from the home battery, **6.68 kWh/day ≈ $610/yr**
  at 25c replacement

Modulation takes exactly the surplus and incurs neither. That is the case for the
project, and it is a *better* case than the one it replaces — it is larger, and it
is structural rather than incidental to one day's price shape.

It also explains `input_number.ev_min_solar_surplus_kw` = 1.4 kW: a workaround for
a controller that cannot follow a curve, writing off the 0.25–2 kW bands
(2.4 kWh/day) as collateral.

**Honest bound recorded in the doc:** 11.1 kWh/day is a ceiling, not a saving.
Realised benefit is limited by what the car actually consumes, which is not yet
characterised. The precisely-known quantity is the 6.05 kWh/day where the two
strategies genuinely differ.

## §7a — E5 actuation design (new)

Written from three live incidents today rather than from theory.

**7a.1 Trigger on the event, not a timer.** At 17:04 the car auto-started at 15 A
on plug-in. The guard decided 0 A immediately and correctly, but the car drew until
**17:15:00** when the `/15` time pattern fired — **11 minutes at 3 kW from the home
battery, ≈14c, purely trigger latency**. Root cause: the automation triggers on a
*state change* of `ev_effective_charge_current`, which was already `0` and stayed
`0`. **A sensor already at the safe value generates no event when the world becomes
unsafe.** New triggers: `ev_plugged_fused` any change, `ev_drawing_power` off→on,
plus a `/5` backstop.

**7a.2 Divergence guard.** If commanded and actual amps disagree by >2 A for >3 min
while eligible, log and re-issue once.

**7a.3 Retire the switch (E6)** — only after E5 runs clean, so there is a fallback
during cutover.

**7a.4 Unplug safeguard (Rich's proposal) — open, not adopted.** Genuine defence in
depth; it holds even when HA is down, which no trigger can. Two blockers: (1)
**persistence unproven** — `charge_current_request` moved on its own around today's
plug cycle (15→16 at unplug, 16→15 at replug, nothing commanded either), so a
commanded 0 may not survive; (2) **it inverts the fail direction** — today the car
charges unless stopped, with a 0 A default it never charges unless commanded, and
during a long HA outage the 55% reserve backstop is gone too. Away-from-home
charging was investigated as a third objection and **dismissed**: all 7 apparent
"away" samples were `eva_location` staleness while the car was demonstrably home.

**7a.5 Location has no fused equivalent.** `device_tracker.eva_location` has the
same staleness as the cable sensor — read `not_home` while the car charged in the
driveway. E2 repointed cable and SoC; location could not be, because lat/long and
geofence were **deliberately never wired** from TeslaMate (sensitive data on the
exposed-credential broker). Preferred resolution: **infer presence from the cable**
— if it is plugged in, the car is home by definition — which makes `at_home`
redundant rather than fixing it.

## Method notes

- Surplus excludes the car's own draw, or it self-cancels the moment charging
  starts.
- Uses native `fox_load_power` (+87 W), never `fox_home_load_power` (+273 W).
- Two of my own queries were wrong before they were right: an `EXISTS` subquery
  whose `ORDER BY`/`LIMIT` is meaningless (produced a bogus "43 away-charging
  samples"), and a `str.replace` substring collision in a test harness
  (`SOC` inside `MINSOC`). Both caught by sanity-checking output rather than by
  reading the code.

## Next

- **E4b** capture replay — needs a clean week of fused plug data, ~27 Jul. Avoid
  perturbing the car until then, or keep any tests contiguous so contaminated days
  are easy to exclude.
- **E5** is designed but gated on E4b.
- **Phase B** (overnight load model) is untouched today and still shadow-only —
  it remains the larger open thread on the battery side.
