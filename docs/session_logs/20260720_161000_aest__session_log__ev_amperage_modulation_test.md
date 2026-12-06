# Session Log — EV Amperage Modulation Proven on the Car; Design Committed

**Timestamp:** 2026-07-20 16:10:00 AEST
**Run type:** interactive (Rich present).
**Scope:** live test on the vehicle proving amperage modulation; design document
for the modulating controller. **No control logic changed** — the EV guard was
temporarily disabled for the test and restored.

## Why

Rich asked whether charging could simply stay on with amperage throttled for price,
instead of the current binary on/off. Answering it required knowing whether the car
honours a commanded low setpoint and what it does at 0 A — neither of which had
ever been observed on this vehicle. Every commanded value in 30 days of history was
15, 16 or 32; nothing below 15 had ever been tried.

## The test (15:48–15:58)

Car had just been plugged in and had **auto-started charging** at ~3 kW, so the
start step was unnecessary. `automation.ev_smart_apply_recommended_charge_current`
was disabled for the duration and restored in a `finally:` block.

**Every step gated on measured `sensor.fox_load_power`, never on switch state.**

| step | commanded | observed |
|---|---|---|
| A | 5 A | held **exactly 5 A / ~1 kW for 3 min**; house 6.71 → 5.00 kW |
| B | 0 A | draw → **0**; house → 0.93 kW (exact house-only baseline); session alive (`teslamate_state` still `charging`) |
| C | 12 A | **resumed ~30 s** (10 A), full 12 A by 60 s, **no switch toggle** |

**Result: the design idea is viable.** Amperage is a complete control surface, 0 A
is a usable pause rather than a stop, and resume carries no wake latency because
the session survives.

**⚠️ Corollary finding — `switch.eva_charge` is not trustworthy.** At baseline it
read `off` while the car was demonstrably drawing 12 A, and flipped to `on`
mid-test without being commanded. It is optimistic/lagging state. This almost
certainly explains why the earlier 14:00 attempt appeared to fail: it was steered
and verified by the switch.

## Correction to an earlier claim in this session

The 14:00 attempt was reported as having "charged ~2.4 kW after 5.5 min". **That
was wrong** — recorder shows no `charger_power`/`charger_actual_current` records at
all in 13:50–14:20, and hourly house load was 0.968 → 0.927 kW (flat). The figure
was almost certainly `fox_pv1_power` = 2.498 (solar) misread as car draw. Both
follow-on observations from that attempt ("5 A stopped it", "12 A wouldn't
restart") are void — there was never a charge running. The correct procedure, used
successfully at 15:48, is to confirm a real house-load delta **before** drawing any
conclusion about amperage.

## Second finding — ~13-minute blind window on every plug-in

The car auto-starts charging when plugged in. TeslaMate saw `plugged_in: on` +
`state: charging` at **15:45**, but `binary_sensor.eva_charge_cable` (tesla_fleet)
stayed **stale at `off`** until ~**15:58**. So `binary_sensor.ev_plugged_fused`
also read `off` and `ev_charge_recommendation` reported "Plug in when convenient"
while the car pulled 3 kW from the home battery.

Root cause: the fusion falls back to TeslaMate only when fleet is
`unknown`/`unavailable`. **A stale-but-valid `off` passes straight through** — the
guard is blind, not unavailable. Self-resolved on the next fleet poll.

Cost today trivial (~0.15 kWh at 12c), but a plug-in during the 37c evening peak is
~24c per event, uncontrolled, every time.

## Committed

`docs/brain_v4/ev-amperage-modulation-design.md` — full design:

- control law emitting a single `target_amps`, budgeted against **where the energy
  comes from** (PV surplus / Force Charge / battery full / cheap grid), because in
  Self Use the FoxESS serves the car from the home battery at ~25c replacement
- write policy (60 s evaluate, 2 A deadband, 120 s dwell) so modulation does not
  become a new chatter and does not hammer the Tesla API
- amps→kW calibrated **closed-loop from measured load**, not an assumed voltage
  (observed 197–240 V; TeslaMate rounds power to whole kW)
- four defects to fix as part of the work, including the staleness fusion and
  re-homing the `.storage` helpers into version control
- phasing E1–E6, with E1/E2 worth doing regardless
- success criteria: ≥90% of cheap/solar energy captured (vs ~14% today), <40 writes
  per day, zero kWh from the home battery in Self Use without an override

## State at close

Restored and verified: charging stopped, `number.eva_charge_current` 15,
`switch.eva_charge` off, apply automation **on**,
`ev_charge_recommendation` correctly "Wait for solar or cheap price",
`ev_plugged_fused` now `on` (fleet caught up). Car 62%, battery 49%.
Test cost ~10c.

## Next

- **E1** (freshness-aware fusion) and **E2** (re-home `.storage` helpers) are
  low-risk and independent — do these first.
- **Do not fix Phase C** (the overnight EV reservation) until E5: the reservation
  cannot be made honest while delivery is non-deterministic.
- Open questions carried into the design doc: minimum commandable amperage (1–4 A
  untested), long-hold behaviour, whether scheduled charging is set on the car, and
  single- vs three-phase confirmation.
