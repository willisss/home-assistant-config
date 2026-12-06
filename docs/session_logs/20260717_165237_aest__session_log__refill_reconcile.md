# Session Log — Reconcile hours_until_refill with ranked_buy_window

1. **Timestamp (AEST):** see filename
2. **Host/context:** MacBook -> ssh `ha` (sudo tee) + HA REST API over https:8123
3. **Scope:** `sensor.brain4_hours_until_refill`, `sensor.brain4_expected_replacement_price`

---

## Finding 1 — they were never contradictory (my earlier claim was wrong)

I had flagged these as "disagreeing": hours_until_refill said 6.8h (tonight) while
ranked_buy_window pointed at tomorrow's midday solar. They are consistent. Both
filter the same forecast on the same `buy_limit`; they differ only in the selector:

- `hours_until_refill`  -> **earliest** eligible = the *duress* refill
- `ranked_buy_window`   -> **cheapest** eligible = the *opportunistic* top-up

Verified live: buy_limit 0.20 -> 34 eligible slots; earliest = Fri 23:30 @ 0.20
(sensor read 6.77h — match); 6 cheapest = Sat 11:30-14:00 @ 0.02-0.03.

The duress reading is the right input to the bridge AND to replacement pricing: a
sale drives SoC to `sell_floor_soc`, which is sized to only just reach that point,
so that is exactly when the battery is forced to buy. Documented on the sensor.

## Finding 2 — the real defect: buy_limit was a booby trap

`buy_limit` does double duty (price ceiling on Force Charge + refill detector via
hours_until_refill). Under the previous "cheapest-N in [now, refill+6h]" model, the
window was buy_limit-dependent while the *selector* was not, producing a cliff:

```
buy_limit 0.30 -> bar 0.2713
buy_limit 0.20 -> bar 0.2713
buy_limit 0.15 -> bar 0.1122   <-- 16c cliff
buy_limit 0.10 -> bar 0.1122
```

Tightening buy_limit 0.20 -> 0.15 means "be STRICTER about buying" yet collapsed the
sell bar 27.1c -> 11.2c and would have begun approving losing sells.

## Fix — price the refill chronologically

The battery only sells energy above `sell_floor_soc`, and the floor is sized to just
reach the refill. Post-sale it sits AT the floor and MUST buy when the refill
arrives — it cannot hold out for something cheaper. So replacement =
**chronological mean of slots in [refill, refill + refill_window]**, not the cheapest
slots lying around in a window.

Refill duration sized to physics: floor ~42% -> ~98% on 40.32 kWh = ~22.6 kWh at
~9 kW = ~2.5h -> **3h**. Window length matters; longer reintroduces the reachability
bug:

```
D=2h: .341 .287 .205 .178 .114  monotonic
D=3h: .327 .285 .190 .160 .112  monotonic   <- chosen
D=4h: .315 .280 .173 .149 .113  monotonic
D=6h: .303 .278 .154 .138 .142  NOT monotonic  <- reaches past refill into midday
   (bars at buy_limit = .30 .20 .15 .10 .05)
```

`brain4_replacement_refill_window_hours` repurposed from "how far past the refill to
search" to "how long a refill takes", set to 3. `brain4_rank_buy_slots` is no longer
an input to this sensor (a cheapest-N min() would re-import the bug).

## Finding 3 — off-by-one, caught by the new attributes

The window start `now + refill_h` landed just PAST the slot it referred to
(hours_until_refill is rounded to 2dp = 36s, and is evaluated a few seconds earlier),
silently dropping the refill slot from its own pricing — and that slot is the
dearest, being the earliest eligible. `slots_used` showed `[0.18, ...]` instead of
`[0.2, 0.18, ...]`. Fixed with a 15-min back-off (< half a 30-min slot, so it cannot
pull in the preceding one). replacement 0.1750 -> 0.1786.

## Files touched

- Remote: `/homeassistant/packages/brain4_{economics,shadow}.yaml`
  (backups: `*.bak_pre_refill_reconcile_20260717_1655`)
- Local: same under `~/HomeAssistant/config/packages/` — md5 parity confirmed both.

## Validation evidence

```
check_config -> valid ; template.reload HTTP=200

sensor.brain4_hours_until_refill = 6.67
  refill_at Fri 23:30 | refill_price 0.2 | selector "earliest eligible" | buy_limit 0.2

sensor.brain4_expected_replacement_price = 0.1786
  refill_window Fri 23:30 -> Sat 02:30 | bounded_by refill+window
  slots_used [0.2, 0.18, 0.19, 0.17, 0.17, 0.17, 0.17]

sensor.brain4_replacement_risk_acceptable = False
  expected_replacement 0.1786 | replacement_true_cost 0.2289 | sell_price_needed 0.283
```

**Live cliff test** (import price 0.37 >> any buy_limit tested, so no charge could
trigger; `select.fox_work_mode` stayed `Self Use` throughout and buy_limit was
restored to 0.20):

```
buy_limit 0.20 -> replacement 0.1786  window Fri 23:30 -> Sat 02:30  bar 0.283
buy_limit 0.15 -> replacement 0.1083  window Sat 08:29 -> Sat 11:29  bar 0.2031   (was 0.1122)
buy_limit 0.20 -> replacement 0.1786  window Fri 23:30 -> Sat 02:30  bar 0.283    (restored)
```

Cliff gone; bar now moves monotonically and in the intuitive direction.

## Outcome

**PASS** — reconciled, defect found and fixed, no unintended actuation.

## Next actions

- Sell side STILL never executed. Bar is now 28.3c vs tonight's 16c peak: correctly
  no sell tonight. Watch the first one.
- `buy_limit` double duty remains by design (bridge + replacement now move together
  coherently) but is non-obvious from the knob. Documented on hours_until_refill;
  consider splitting into a separate `refill_detect_limit` if it ever bites.
- Open: MQTT credential rotation (awaiting Rich's decision).
