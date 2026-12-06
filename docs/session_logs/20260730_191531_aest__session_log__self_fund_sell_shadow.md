# Session log: Brain4 self-fund sell shadow

**When:** 2026-07-30 19:15 AEST
**Scope:** new inert shadow sensor, no live decision/actuator touched.

## What was asked

Following on from today's status review (which found a genuine EV_PROTECT
hysteresis bug causing ~1000 mode flips 15:41-16:01, and a discussion of
whether tonight's forecast could clear a sale): Rich asked whether selling
spare battery capacity could net today's grid cost to zero, and whether any
already-staged shadow work lines up to support that as a design target.

Two existing shadows were identified as relevant but unused for this purpose:
- **Tranche/cost-basis ledger (Decision 2)** -- proven engine, shelved only
  because no sale it approved differed from what the live replacement-risk
  gate already decided. Under a "clear today's cost" goal the relevant test
  becomes the ledger's own per-tranche cost, not the replacement-risk bar.
- **Ranked engine sell side (Step 6c)** -- already ranks today's remaining
  slots by price (`sensor.brain4_ranked_shadow` `sell.schedule`), advisory
  only. That's the timing half of the same idea.

Rich said "ok - look at sell down to cover today's cost" -- built it as a new
inert shadow rather than just discussing it further.

## What was built

New file `/config/packages/brain4_self_fund_shadow.yaml`, package key
`brain4_self_fund_shadow_pkg`, one trigger-based template sensor
`sensor.brain4_self_fund_shadow`.

Logic (`variables:` computed once per 5-min trigger, referenced by both
`state:` and `attributes:` -- deliberately NOT the twin-recompute-per-block
style used elsewhere in `brain4_shadow.yaml`, to avoid the exact
decision/reason-mirror drift class of bug hit on 2026-07-17):

1. `net_cost_to_date` = `fox_grid_consumption_energy_today_cost` -
   `fox_feed_in_energy_today_compensation` (today's net grid spend so far).
2. `safe_kwh` = min(`brain4_ledger.sellable_kwh_now`,
   `brain4_usable_battery_kwh`) -- never proposes selling past what the live
   bridge/sell-floor calc already guards for the next refill.
3. Walks `brain4_ranked_shadow`'s `sell.schedule` (today's remaining ranked
   slots, price descending) allocating `min(discharge-rate cap for the slot
   duration, remaining safe kWh, kWh needed to close the remaining target)`
   to each slot until the target is cleared or capacity runs out.
4. State: `covered` / `achievable` / `short_$X.XX` / `no_window_left`.
   Attributes carry the full plan (time/price/kWh/revenue per slot), the
   inputs used, and `feasible`.

**Known simplification (documented in the file header):** ledger sellable
kWh is taken at the ledger's last-tick CURRENT sell price, not re-evaluated
per future slot price (the python engine's `sellable_kwh()` isn't exposed as
a callable service). On 2026-07-30 (cheapest tranche $0.00034/kWh) this never
binds before the bridge ceiling does, so it costs nothing today -- flagged
to re-check if cost basis ever climbs near forecast sell prices.

`max_discharge_kw` reads `input_number.brain4_discharge_kw` live rather than
a hardcoded constant (per the project's standing "never hardcode a limit
that has a live entity" rule from the EV 12A/32A ceiling history).

## Verification

- YAML parsed clean with the project's `!include`-tolerant loader.
- `homeassistant/check_config` service: no errors.
- `template.reload` (isolated -- reloads only the template platform, no core
  restart, no `initial:` exposure).
- Isolation grep (`brain4_self_fund` across packages/automations): only the
  new file itself.
- `unique_id: brain4_self_fund_shadow` count across all packages: 1 (no
  duplicate-unique-id ghost risk).
- Docker logs, 5 min post-reload: zero errors/exceptions.
- Live output after first trigger fire (19:15 AEST):
  ```
  state: achievable
  net_cost_to_date_aud: 0.807
  target_dollars_aud: 0.807
  safe_sellable_kwh: 32.96
  plan: [{time: 2026-07-30T20:30:00+10:00, price: 0.24, kwh: 3.363, revenue: 0.8071}]
  dollars_remaining_after_plan: -0.0001
  feasible: true
  ```
  A single 30-min slot at tonight's forecast peak ($0.24, 8:30pm) using
  ~3.4 kWh of the 33 kWh currently-spare capacity would exactly net today's
  cost to zero.

## Status

Shadow-only, feeds no decision. Not yet added to the unified scorecard
(`brain4_shadow_scorecard.py`) or given a maturity/soak gate -- this is a
day-zero observation surface, not a cutover candidate yet. No live file was
backed up before this change because no existing file was modified (new file
only); `configuration.yaml`'s `packages: !include_dir_merge_named packages`
picks it up automatically, no other file touched.

## Open follow-ups

- Watch it for a few days across a range of cost-basis/forecast conditions
  before treating its numbers as reliable, same discipline as every other
  Brain4 shadow.
- If this is ever wired toward a live decision, it still needs the same
  external-review cycle the six-step cutover plan used for buy-side changes
  -- selling based on "clears today's bill" instead of "clears
  replacement-risk" is a deliberate policy loosening, not just an engine
  swap, and deserves the same scrutiny Step 1-6 got.
