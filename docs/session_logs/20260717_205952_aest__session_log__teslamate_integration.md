# Session Log — Wire TeslaMate into Brain4

1. **Timestamp (AEST):** see filename
2. **Host/context:** MacBook -> ssh `ha` (sudo) + HA REST + websocket + Supervisor API
3. **Scope:** Rich exposed 26 TeslaMate MQTT sensors. Plan approved in plan mode.

---

## Delivered (4 parts, in dependency order)

**Part 4 — staleness guard (prerequisite).** Enabled `binary_sensor.teslamate_running`
(platform `hassio`, shipped `disabled_by: integration`) via websocket
`config/entity_registry/update`, then reloaded the Supervisor config entry to
materialise it. Reads `on`.

**Part 1 — fused EV signals** (`ev_charge_guard.yaml`): `sensor.ev_soc_fused`,
`binary_sensor.ev_plugged_fused`, `sensor.ev_charge_limit_effective`. Prefer
tesla_fleet, fall back to TeslaMate, `unavailable` when both are unusable. Each
carries a `source` attribute. Repointed 8 refs across the 3 EV blocks in
`brain4_shadow.yaml`; zero direct fleet refs remain there.

**Part 2 — limit sync**: `automation.ev_sync_car_charge_limit_to_brain4_target` writes
`ev_smart_target_soc` -> `number.eva_charge_limit` when the car is awake and they
disagree. Never wakes the car; skipped in trip mode. Plus
`binary_sensor.ev_charge_limit_synced` for drift visibility.

**Part 3 — the coordination gap**: `binary_sensor.ev_drawing_power` (three independent
signals) + one `ev_protect` branch in the Brain4 Decision tree, placed last before the
`Self Use` default, with mirrored `EV_PROTECT_GRID_FEED` /
`EV_DRAWING_BATTERY_CHEAPER` reasons.

## Corrected my own premise (twice)

**1. tesla_fleet is NOT unreliable.** I began building a case that it was chronically
blind. Time-weighted over 7 days it was unusable **0.2%** (cable) / **0.1%** (SoC),
and after the 15 Jul restart it repopulated in **one minute**. The real gap is narrow
but sharp: *HA restart + car asleep = blind until the car wakes*. That is exactly the
live state tonight. So this is **failover, not replacement** — fleet always wins when
it has a value.

**2. Dropped the "defensive sizing" from my own approved plan.** The plan said to size
EV demand against `ev_charge_limit_effective`. Tested before implementing: car at 89%,
limit 100 -> headroom 7.7 kWh, but the overnight trough (16-20c) is far above the 6c
cheap line, so the EV guard BLOCKS charging overnight. That would have reserved 7.7 kWh
for a charge that cannot happen and bought it at ~17c — the exact over-reserve failure
the plan's own "failure direction" note warned about. Rich's actual choice was the
*push* (Part 2), which is implemented. Demand still sizes against `ev_smart_target_soc`.

## Validation evidence

```
check_config valid (x2) ; template/automation reload 200 ; no restart needed
YAML parsed on-host with an HA-tag-tolerant loader BEFORE every upload

FAILOVER (fleet blind right now — all 12 eva_* unknown):
  ev_soc_fused              89.0   source=teslamate
  ev_plugged_fused          on     source=teslamate
  ev_charge_limit_effective 100.0  source=teslamate   (brain_target 80 -> mismatch visible)

BRAIN EPISTEMICS CHANGED, NUMBERS DID NOT:
  before: ev_valid=False (cable unknown)  -> EV demand 0 by BLINDNESS
  after : ev_valid=True  (via TeslaMate)  -> EV demand 0 by KNOWING the car is full
  overnight_required 6.98 | SURPLUS | Self Use | Self Use | write_gate True — unchanged

STALENESS GUARD (the key safety property) — addon stopped via hassio.addon_stop:
  teslamate_running        off
  ev_soc_fused             unavailable   <- NOT the retained 89
  ev_plugged_fused         unavailable   <- NOT the retained "on"
  ev_charge_limit_effective unavailable
  brain: overnight_required 6.98, Self Use — safe default, unchanged
  addon restarted -> full recovery in 10s

DECISION BRANCH — rendered BEFORE deploy (bar = 0.235):
  5c  + drawing -> FORCE CHARGE     20c + drawing -> FORCE CHARGE
  25c + drawing -> Self Use         37c + drawing -> Self Use  (battery genuinely cheaper)
  5c  + idle    -> Self Use
```

## Notes

- A first attempt to stop the addon **silently did nothing** — the slug lookup returned
  empty so `ha addons stop` got no argument, and the `ha` CLI is unauthorized from the
  SSH addon anyway. Caught by reading the output rather than assuming; redone via
  `hassio.addon_stop` with slug `6be3d3da_teslamate` (from the registry unique_id prefix).
- zsh word-splitting broke a test loop again (`set -- $scenario`). Drive multi-value
  loops from Python, not zsh.

## Files touched

- Remote+local: `packages/ev_charge_guard.yaml` (+263), `packages/brain4_shadow.yaml` (+59)
  (backups `*.bak_pre_teslamate_20260717_20{50,55}`); `docs/brain_v4/CURRENT_STATE.md` §5/§6
- Registry: `binary_sensor.teslamate_running` enabled
- md5 parity confirmed on both packages.

## Outcome

**PASS** — all 4 parts live, brain provably unchanged while healthy, staleness guard
proven by fault injection.

## Next actions

- **Watch `select.fox_work_mode` change count tomorrow** — the `ev_protect` branch is
  new and untested against a real charge. If the car cycles near the 23.5c bar it may
  flap; add hysteresis if so.
- **Confirm the limit sync lands on the next natural wake** (`ev_charge_limit_synced`
  -> on, car limit 100 -> 80). Currently `car_awake: false`, waiting — as designed.
- `v2_parity` on `brain4_solar_surplus_power_kw` should read `match` in daylight.
- 6 orphaned v1-era `arbitrage_brain_*` entities still pending a decision.
- **MQTT rotation is now higher-stakes**: TeslaMate publishes precise GPS to the same
  broker whose `addons` credential sits in git history.
