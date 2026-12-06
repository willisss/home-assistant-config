# Session Log — Brain4 Expected Replacement Price horizon

1. **Timestamp (AEST):** 2026-07-17 16:41
2. **Host/context:** MacBook -> ssh `ha` (192.168.1.9, hassio, sudo) + HA REST API over **https**:8123
3. **Scope:** `sensor.brain4_expected_replacement_price` — fix the horizon that sets the battery sell bar.

---

## Trigger

Rich: *"I seem to be getting free solar, and buying lots of very cheap energy, but I
have to wait until a $0.32 sell price to make money??"* He was right; two bugs found.

## Bug 1 — original horizon, too pessimistic

`expected_replacement_price` searched `now -> now + hours_until_refill`: only the
interim BEFORE the next cheap refill. That is the expensive stretch you would never
buy in, and it excluded the cheap refill itself — the one thing the sensor exists to
price.

At 16:25: hours_until_refill 7.24 -> horizon 16:25..23:40, cheapest 6 = 26.67c ->
sell bar **38.31c**, blocking a 31c slot worth taking.

## Bug 2 — my over-correction, caught before it traded

First fix was a flat 24h horizon (approved as "option 1" on my stated estimate of
replacement ~14.8c / bar ~24.9c). Applied live, it actually produced replacement
**2.83c** / bar **15.09c** — my estimate was wrong.

Cause: the six cheapest slots in 24h were ALL tomorrow's solar trough (Sat
11:30-14:30 @ 2-3c, 19-22h out). The battery cannot wait 20h to refill; it must carry
the house overnight. `hours_until_refill` = 6.9h and the overnight trough is 16-20c.
The gate would have approved tonight's 16c sell and rebought at 17c hours later — a
certain loss, and it would have been this system's **first ever sell**.

Caught by verifying the live number against the prediction rather than assuming.

## Lesson

A cheap slot is only a valid replacement price **if the battery can survive long
enough to reach it**. An unreachable trough understates the cost of a sale exactly as
badly as the peak overstated it.

Not double-counted against `sell_floor_soc`: the floor answers "will the house have
power?"; replacement answers "what will it cost to put back what I sold?". The floor
guarantees survival to the next refill — which is why replacement must be priced AT
that refill, not beyond it.

## Fix applied

`horizon = min(cap, hours_until_refill + refill_window)`

New helpers (neither carries `initial:` — the trap that wiped friction/haircut
earlier today; set once via API, persisted by restore_state; if lost they fall back
to `min:`, which shortens the horizon and RAISES the bar, so the failure direction is
"refuses to sell", not "sells at a loss"):

- `input_number.brain4_replacement_horizon_hours` — CAP = **24**
- `input_number.brain4_replacement_refill_window_hours` — **6**

Expensive interim slots remain in the window but are harmless — they never survive
the cheapest-N sort. Mean-of-cheapest-6 retained so no single freak slot dominates.
Added `horizon_hours` / `horizon_end` / `bounded_by` / `hours_until_refill` /
`cheapest_slots_used` attributes so the horizon is auditable from the UI.

## Files touched

- **Remote:** `/homeassistant/packages/brain4_economics.yaml`
  (backup: `brain4_economics.yaml.bak_pre_replacement_horizon_20260717`)
- **Local:** `~/HomeAssistant/config/packages/brain4_economics.yaml` (md5 parity confirmed)

## Validation evidence

```
check_config -> {"result": "valid", "errors": null, "warnings": null}
input_number.reload HTTP=200 ; template.reload HTTP=200

sensor.brain4_expected_replacement_price = 0.1683
  horizon_hours        12.85      bounded_by: refill+window
  horizon_end          Sat 05:29
  hours_until_refill   6.85
  cheapest_slots_used  [0.16, 0.17, 0.17, 0.17, 0.17, 0.17]

sensor.brain4_replacement_risk_acceptable = False
  sell_price 0.11 | replacement_true_cost 0.2213 | sell_price_needed 0.2712

replacement-risk bar  0.2712  (0.1683/0.88 + 0.03 + 0.05)
cost-basis bar        0.1509  (0.08/0.88 + 0.03 + 0.03)
binding bar           0.2712
  tonight's best sell 0.16 -> correctly blocked (rebuy 0.17)
  a 0.31 slot              -> would sell
```

Net effect: sell bar **38.31c -> 27.12c**. Complaint addressed; no losing trade opened.

## Environment notes (for the next session)

- `scp`/sftp subsystem is **not** available on the `ha` addon — use
  `ssh ha "sudo tee <path>" < file`.
- `/config` is a symlink to `/homeassistant`; the `hassio` user cannot write it
  directly. **sudo is available** and required.
- HA API is **https** (self-signed -> `curl -sk`). Plain http returns HTTP 000.

## Outcome

**PASS_WITH_NOTES** — fix live and verified. Note: an intermediate state (flat 24h,
bar 15.09c) was live for ~10 minutes. No sell fired in that window (verified: sell
requires >= bar and the price never exceeded 0.11 during it), and the system has still
never executed a sell.

## Next actions

- Watch for the first sell; the sell path remains unproven end-to-end.
- Reconcile `hours_until_refill` vs `ranked_buy_window`: they currently disagree about
  when the refill happens (6.9h -> tonight's 20c trough vs tomorrow's 2c solar). The
  replacement price now depends on `hours_until_refill`, so its correctness matters
  more than before.
- Still open: MQTT credential rotation (awaiting Rich's decision).
