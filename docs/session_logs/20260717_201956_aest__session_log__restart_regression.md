# Session Log — HA restart: regression test of the day's hardening

1. **Timestamp (AEST):** see filename — restart issued 20:16:14, API back 20:16:47 (~20s)
2. **Host/context:** MacBook -> HA REST API over https:8123
3. **Scope:** Restart HA. Intended to clear 2 inert agree counters; became the first
   real test of every `initial:`/`restore_state` fix made since 15 Jul.

---

## The stated reason was already moot

I said a restart was needed to clear `counter.brain4_agree_count` /
`brain4_disagree_count` because the counter domain has no reload service. **Wrong** —
the websocket `config/entity_registry/remove` during the v2 purge had already removed
them. They were absent from the pre-restart snapshot. The restart was not needed for
that.

It was worth doing anyway, for what it *did* test.

## Method

Predicted the outcome BEFORE restarting, by parsing every `input_number` block's
`initial:` out of the live packages and diffing against live state. Then snapshotted
71 entities, restarted, re-snapshotted, diffed.

Prediction: 5 cost-basis helpers would revert (self-healing), 6 no-`initial:` helpers
would depend on `restore_state`, and every tuning knob's `initial:` matched live so
none should move.

## Result: 71 entities, 0 gone, 0 new, 2 changed

Both changes were the battery discharging during the restart, not reverts:

```
input_number.brain4_last_battery_discharge_total_kwh  3771.0        -> 3771.1
input_number.fox_corrected_discharge_total_kwh        3769.659...   -> 3769.674...
```

## What this actually proved

**1. The 15 Jul accumulator-zeroing bug is fixed.** These were wiped to 0 by the
15 Jul 21:45 restart (making the bias sensor read a garbage 3739.99). They survived:
```
fox_corrected_charge_total_kwh        3036.678408901   (identical)
fox_corrected_discharge_total_kwh     3769.68...       (normal drift only)
fox_corrected_charge_day_start_kwh    3035.4
fox_corrected_discharge_day_start_kwh 3761.3
bias sensor: 1.42 kWh   <- sane (was 3739.99 garbage post-15-Jul)
```

**2. The no-`initial:` + `restore_state` pattern works.** Both helpers created today
restored exactly; neither fell back to its `min:`:
```
brain4_replacement_horizon_hours        24.0   (min: 1)
brain4_replacement_refill_window_hours   3.0   (min: 1)
```

**3. The tuning knobs the 15 Jul restart silently reverted did NOT move**:
```
brain4_battery_friction_aud_per_kwh  0.03   (was silently -> 0.0 on 15 Jul)
brain4_solar_haircut_pct             25.0   (was silently -> 35 on 15 Jul)
```

**4. Cost basis self-healed as designed** — the `initial:` fossils (2.08/12.283 =
0.169) did not stick:
```
stored_cost_total 1.226 | costed_energy 15.322 | cost_basis 0.08 | valid on
required_sell 0.1509 | replacement 0.1767
```
Note 15.322 x 0.08 = 1.226 exactly: the basis has been pinned at `anchor_basis_cap`
throughout, so re-anchoring reproduces the same numbers. That is why the diff shows
them unchanged rather than revert-then-heal.

**5. Brain4 took control immediately and cleanly:**
```
write_gate_open True | effective_desired_mode "Self Use" (AUTO_SELF_USE)
work_mode Self Use | data_fresh True | armed on | shadow off
brain4_apply_foxess_mode on | brain4_arm_on_restart on
```
The simplified 4-condition gate (`armed and not shadow and fresh and manual != Hold`)
came up correctly on a cold start — its first real exercise.

No brain/fox errors in the startup log. v2/cutover/agree entities: 0. Entity count
2658.

## Outcome

**PASS** — a clean restart that regression-tested every `initial:`/`restore_state` fix
from 15-17 Jul. All held.

## Next actions

- Decide on the 6 orphaned v1-era `arbitrage_brain_*` entities.
- Sell side STILL never executed — bar 28.3c (replacement 0.1767) vs tonight's ~16c peak.
- Open: MQTT credential rotation (awaiting Rich's decision).
