# Session Log — End-of-session full audit

1. **Timestamp (AEST):** see filename
2. **Host/context:** MacBook -> ssh `ha` + HA REST/websocket + recorder DB
3. **Scope:** "Run another full analysis to make sure we are all finished."

---

## Mechanical sweep — all green

| Check | Result |
|---|---|
| git tree | clean; **14 commits** today |
| live == repo | **11/11 files** in sync (md5) |
| entity references resolve | **162/162** |
| duplicate `unique_id`s | none |
| new ghosts from today | none |
| fail-direction of every default | all fail CLOSED |
| `ev_protect` placement | after sell branches, immediately before the Self Use default |
| check_config | valid |
| HA log (brain/fox/ev/template) | no errors or warnings |
| `fox_work_mode` writers in automations.yaml | **0** — Brain4 is sole writer |

## Found and fixed during the sweep

**1. One dangling reference — mine.** `sensor.solar_brain_solar_surplus_power_kw`
at `brain4_shadow.yaml:476`: the `v2_parity` attribute I added to prove the
surplus re-home was byte-identical. It did its job (read `match` while both ran),
but v2 was deleted hours later, so it could only ever report `v2 retired/absent`
— and it was the last package reference to a non-existent entity. Removed; my own
rehome session log had listed this as a follow-up. 162/162 refs now resolve.

**2. The docs described a system that no longer exists.**
- §1's posture table cited `automation.arbitrage_brain_v2_apply_foxess_mode` =
  `off`. It is **deleted**, not off. Replaced with the real four-term write gate
  (`armed AND not shadow AND data_fresh AND manual != Hold`) and how to stop
  Brain4 writing.
- §3.1 said **"49 v2-era entities are still live and computing"**. They are gone.
  Rewritten as history + what the retirement taught + the 6 remaining v1-era
  orphans.
- The runbook pointed at `arbitrage_brain_v2_snapshot` as an audit surface.
- Header re-dated 09:15 -> 21:05.

**3. Six traps added to the runbook**, each paid for today: audit defaults by
FAIL DIRECTION not presence; never positively match an unobserved string;
retained MQTT lies once its publisher dies; re-grep after a scripted multi-site
edit; `initial:` bites on restart not reload; deleting YAML strands dashboard
cards and leaves ghosts.

## The headline metric

**`select.fox_work_mode` changes per day:**
```
12 Jul  35
13 Jul  59
14 Jul  34
15 Jul  41
16 Jul  30
17 Jul   6    <- today
```
Target was <15/day. The flapping fixes hold.

## Live posture at close

```
write_gate_open True | decision Self Use | work_mode Self Use | data_fresh True
armed on | apply automation on | bridge SURPLUS
SELF_USE buy=0.22 sell=0.12 soc=35 bridge=SURPLUS
cost_basis 0.0801 | valid on | required_sell 0.151 | replacement 0.2022
ev_soc_fused 89.0 (source=teslamate) | ev_drawing_power off | ev_effective_charge_current 0A
```

## Outcome

**PASS** — session complete. Everything committed, synced, verified.

## Outstanding (carried forward, none blocking)

1. **Sell side has still never executed** — the only unproven path. Bar ~28c vs a
   ~16c winter export peak. Correct, not broken.
2. **`ev_protect` is untested against a real charge.** Watch the work-mode change
   count tomorrow; if the car cycles near the ~23.5c bar it may flap -> add
   hysteresis.
3. **TeslaMate `charging_state` vocabulary unverified** — the car has not charged
   since exposure. `ev_drawing_power` deliberately avoids the string; watch the
   diagnostic attribute on the first charge to confirm it reads `Charging`.
4. **Limit sync pending a natural wake** — `ev_charge_limit_synced` off,
   `car_awake: false`. Should push 100 -> 80 on the next wake.
5. **6 orphaned v1-era `arbitrage_brain_*` entities** — pending a decision.
6. **MQTT credential rotation** — now higher stakes: TeslaMate publishes precise
   GPS to the same broker whose `addons` credential is in git history.
7. Two pre-existing Energy-dashboard ghosts (`fox_feed_in_energy_total_compensation`,
   `fox_grid_consumption_energy_total_cost`) — cosmetic, predate today.
