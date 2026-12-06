# Session Log — Final deep dive (end of day)

1. **Timestamp (AEST):** see filename
2. **Host/context:** MacBook -> ssh `ha` + HA REST + recorder DB
3. **Scope:** "Run the final deep dive over the brain for tonight."

---

## New check introduced: decision vs reason consistency

`brain4_shadow.yaml` carries **two near-identical copies of the decision logic** —
the `Brain4 Decision` template and the `Brain4 Reason` mirror. Tonight's ev_protect
bug was them drifting apart, and a `str.replace` silently hitting both. So the sweep
now compares every shared gate variable between the two copies.

**It found a real bug on its first run.**

## Found and fixed

**`profitable_sell` had drifted — a fail-OPEN in the diagnostic.**
```
decision  line  991:  req_profit = required_profitable_sell_price | float(999)   fails CLOSED
reason    line 1174:  req        = required_profitable_sell_price | float(0)     fails OPEN
```
If that sensor went unavailable, the decision correctly refuses to sell
(`sell_now >= 999` is false) while the reason string would claim `RANKED_SELL` /
`HARD_SELL` (`sell_now >= 0` is true). **A diagnostic that lies exactly when you are
debugging a mismatch is worse than no diagnostic.** Both now use 999.

`arb_buy_ok` also flagged, and was a **false positive** — the reason factors the same
expression into a named `arb_margin` for display. Verified rather than assumed.

## Full sweep — all green

| Check | Result |
|---|---|
| git tree | clean; **17 commits** today |
| live == repo | **11/11** files (md5) |
| entity references | **162/162** resolve |
| duplicate `unique_id`s | none |
| decision/reason mirror | consistent (after the fix above) |
| fail-direction, all 8 economics inputs | all fail CLOSED |
| check_config | valid |
| log errors (brain/fox/ev/template) | none |
| `fox_work_mode` writers | 0 in automations.yaml — Brain4 sole writer |

## Closing state

```
write_gate True | Self Use | data_fresh True | armed on | shadow off | override Auto
bridge SURPLUS | overnight_required 6.89 kWh | soc 36% | sell_floor 35
cost_basis 0.0877 | valid on | required_sell 0.1597 | replacement 0.1817
trip_mode OFF | ev_soc_fused 90 (source=fleet) | ev_plugged_fused on (source=fleet)
ev_charge_limit_effective 80 (source=fleet) | ev_charge_limit_synced ON
ev_drawing_power off | teslamate_running on
modbus_down off | gateway_reachable on | grid_health_problem off
```

## THE metric

`select.fox_work_mode` changes per day:
```
13 Jul  59
14 Jul  34
15 Jul  41
16 Jul  30
17 Jul   8   <- today, including a forced EV charge test and ~20 template reloads
```

## Tonight's charger test — all five open questions closed

| test | result |
|---|---|
| `charging_state` vocabulary | ✅ confirmed `Charging` (assumption was right; not trusting it was still correct) |
| `ev_drawing_power` | ✅ fired on measured 2-3 kW / 12 A |
| `ev_protect` | ✅ fired — **and proved itself net-negative**; corrected same night |
| fused failover -> fleet | ✅ flipped back cleanly when the car woke; same values |
| limit sync 100 -> 80 | ✅ fired on a natural wake at 21:44:25, `synced` ON |

**tesla_fleet was NOT stuck** — it recovered fully once the car was properly awake
(~90 min after the restart, vs ~1 min on 15 Jul when the car was already awake). My
"that integration looks stuck" call was premature; it was a slow recovery, not a
failure.

## Outstanding (carried forward, none blocking)

1. **Sell side still never executed** — the only unproven path. Bar ~24c
   (`replacement 0.1817 / 0.88 + 0.03 + 0.05`) vs a ~16c winter export peak. Correct,
   not broken.
2. **`ev_protect` v2 untested against a real cheap-grid charge.** It has only been
   proven to DECLINE correctly (at 22c). Its firing path (<=6c) is unexercised.
3. **`ev_charge_recommendation` reads raw tesla_fleet**, so it reported `Away` with
   the car home and plugged in while fleet was blind. It is a `.storage` UI helper,
   not version-controlled, and it is the FIRST gate in the EV chain — it overrides
   trip mode. Re-homing it into a package and pointing it at the fused sensors is the
   obvious next job.
4. **6 v1-era `arbitrage_brain_*` entities are LOAD-BEARING** — `solar_headroom_buffer`
   feeds `EV Charge Recommendation`. **Do not delete.** Re-home first.
5. **MQTT credential rotation** — now higher stakes: TeslaMate publishes precise GPS
   to the same broker whose `addons` credential sits in git history.
6. Two pre-existing Energy-dashboard ghosts — cosmetic, predate today.

## Outcome

**PASS** — session closed. 17 commits, everything synced and verified.
