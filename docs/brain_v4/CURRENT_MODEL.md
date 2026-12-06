# Brain4 Current Model

**Status:** live operational model, explained from the active configuration and
the read-only live snapshot of 2026-09-07 20:01 AEST. This is a map of what the
system does now—not a promotion plan or a record of every historical experiment.

## The short version

Brain4 is a conservative battery/EV coordinator. It decides whether the FoxESS
inverter should remain in `Self Use`, enter `Force Charge`, enter `Force
Discharge`, or use `Feed-in First`. A separate EV controller chooses a Tesla
charge current. The two loops share facts, but neither can take ownership of the
other's actuator.

The normal outcome is `Self Use`. Every positive action needs its own evidence;
missing operational inputs drive the inverter back to `Self Use` and the EV to
0 A.

## What is live

| Concern | Current model | Sole physical writer |
| --- | --- | --- |
| FoxESS mode | `brain4_shadow.yaml` computes `sensor.brain4_decision`; `brain4_apply.yaml` applies it through safety, cooldown and grid-cap checks | `brain4_apply.yaml` → `select.fox_work_mode` |
| FoxESS charge/discharge power | Apply layer sets the power before a force mode and constrains Force Charge to available site headroom | `brain4_apply.yaml` → Fox power numbers |
| Overnight reserve | The live requirement uses the EV-decontaminated hour-of-day load profile when valid; it falls back to the old proven estimate when that input is not valid | No separate actuator; it feeds the battery decision |
| EV amperage | The promoted EV law computes a target; a second clamp and one automation apply it | Automation `1778531474733` → `number.eva_charge_current` |

`brain4_shadow.yaml` and `brain4_load_shadow.yaml` are historical filenames.
They are not, by themselves, evidence that their contents are inactive.

## Battery decision, in order

The core decision reads current Amber prices, fast battery SoC/energy, FoxESS
power and mode, bridge/overnight need, solar state, EV demand, policy helpers,
and economic sensors. The first applicable branch wins:

1. If disarmed, retain the reported mode; if operational data is stale, choose
   `Self Use`.
2. A separately armed, tightly bounded insurance-canary request may choose
   `Force Charge`.
3. A genuine bridge shortfall may choose `Force Charge`, but only at or below
   the buy limit and while below the target SoC.
4. A spike or profitable hard sell may choose `Force Discharge`, but only with
   valid cost basis, replacement-risk approval, sell permission, SoC headroom,
   and a profitable price.
5. Cheap/aggressive or economic ranked buys may choose `Force Charge`.
6. A profitable ranked sell may choose `Force Discharge` under the same sell
   safeguards.
7. A safe solar-spill condition may choose `Feed-in First`.
8. Ranked/pre-charge conditions may choose `Force Charge` to cover an overnight
   gap at an acceptable price.
9. If an EV is demonstrably drawing and grid energy is cheaper than consuming
   and later replacing house-battery energy, `EV_PROTECT_GRID_FEED` may choose
   `Force Charge`. It is deliberately lower priority than the preceding safety,
   bridge, buy, sell, and spill branches.
10. Otherwise, choose `Self Use`.

`sensor.brain4_reason` names the branch and records the main numerical context.
It is the quickest explanation of a live decision; `brain4_decision_log` is the
Recorder audit trail of what the apply layer actually did.

## Apply layer: what prevents a bad command

The decision sensor does not write the inverter. `brain4_apply.yaml` is the
single writer and enforces these boundaries:

- `Hold` stops without writing; disarm/shadow mode suppress normal writes.
- Stale operational data can return an active force mode to `Self Use`.
- Force Charge needs valid grid, charge, and discharge measurements. It derives
  site headroom from grid draw plus battery-supported load, then applies the
  configured grid budget and margin.
- Invalid or insufficient headroom refuses Force Charge entry and returns an
  active unsafe Force Charge to `Self Use`.
- Mode cooldown and minimum power delta avoid routine chatter. Safety returns
  bypass that cooldown.

Apply observability keeps those paths separate: `counter.brain4_apply_cooldown_block_count`
counts routine anti-chatter skips, while `counter.brain4_apply_safety_block_count`
counts Force Charge requests refused or returned by a safety gate. The latter is
therefore not inflated by ordinary cooldown activity. The cooldown counter is
configured for the next planned Core restart because this Home Assistant build
does not expose a `counter.reload` service; no restart is needed for the safety
counter's corrected runtime behavior. Its pre-split accumulated value includes
ordinary cooldown skips, so interpret the safety-only trend from the deployment
baseline onward.

`Force Discharge` is still a live core capability, but this is not evidence that
the newer paired-carry or self-fund-sell proposals are live.

## EV loop

The EV loop uses fused Tesla Fleet/TeslaMate facts, the car target, plug state,
laundry state, current Amber price, solar surplus, FoxESS state, and Brain4
context. It produces `sensor.ev_shadow_target_amps`, then
`sensor.ev_effective_charge_current` clamps it independently before automation
`1778531474733` writes the car.

- 0 A is the explicit safe pause.
- Positive charging requires a valid plugged/healthy source and a safe laundry
  state. `Heavy` or invalid laundry state yields 0 A; `Active` derates to the
  configured low current.
- The upper ceiling is the charger’s runtime-reported `max`, read independently
  by both clamps. It was 32 A in the 2026-09-07 snapshot; 12 A is only the
  missing-attribute fallback from the pre-dedicated-circuit era.
- The EV writer never writes the FoxESS mode. Brain4 remains the sole inverter
  writer.

## Analytical systems: their actual authority

| System | Status now | What it can affect |
| --- | --- | --- |
| EV-decontaminated overnight load | **Promoted live input** | `brain4_overnight_required_kwh`, with an old-formula fallback |
| Cost-basis ledger | Shadow | Evidence only; it does not replace the live sell economics |
| Statistical load/price outlooks | Shadow | Calibration and scorecard only |
| Solar sufficiency model | Analytical source | May inform insurance planning, never writes an actuator |
| Insurance decision + canary request | Guarded live input | May request the existing Brain4 Force Charge path only when explicitly enabled and all rank, freshness, price, latch, confidence, time-window, and SoC caps pass |
| Exact ranked shadow engine | Partly guarded | Its exact buy binary supports the insurance canary; its sell side remains advisory |
| Unified scorecard | Shadow | Health, calibration and maturity evidence only |
| EV reserve recovery | Shadow | No EV-current consumer; source coordination and natural-episode evidence remain blockers |
| Self-fund sell | Shadow | Diagnostic only |
| Paired carry | Offline design/replay | No package, entity, helper, state file, decision consumer, or actuator exists |
| Step 6a replacement-price variant | Retired | Not a promotion candidate |

## Current limits of the model

- There is no promoted paired-carry sell strategy.
- There is no promoted EV reserve-recovery policy.
- The scorecard is healthy but still `building`: it is evidence collection, not
  a signal to promote its components.
- The current overnight-load P90 is conservative, while its P50 calibration
  merits a focused review before any live model tuning.
- Some historical metadata still says “12 A”; use the active EV clamps and this
  document for the runtime-ceiling contract.

## How to check the model in one minute

1. Read `sensor.brain4_decision` and `sensor.brain4_reason`.
2. Confirm `input_boolean.brain4_controller_armed = on`,
   `input_boolean.brain4_shadow_mode = off`, and manual override is `Auto`.
3. Confirm `sensor.brain4_data_fresh = True` and inspect its governed source
   timestamps rather than relying only on its own unchanged timestamp.
4. Check `sensor.brain4_effective_desired_mode`, `select.fox_work_mode`, and the
   latest `brain4_decision_log` event when a physical transition matters.
5. Check `sensor.brain4_shadow_scorecard` for data quality and promotion
   blockers—not as an actuator command.

For exhaustive entity ownership and failure behaviour, read
`BRAIN4_INTERFACE.md`. For historical decisions, use `HISTORICAL_INDEX.md`.
