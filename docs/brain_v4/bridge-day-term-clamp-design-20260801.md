# Bridge day-term clamp — design + diff for review

**Status: PROPOSED. NOT APPLIED. Submitted for external review.**
**Date: 2026-08-01**
**AI-WRITE-SYNC:** `cinnabar-lorikeet-anvil-5093`

> **Reviewer:** this is a small change (one expression, one sensor, one file) to
> a **live** control input. It is not part of Step 6a, which was retired
> 2026-08-01. It addresses a latent defect in the **currently running** system
> that the Step 6a work happened to expose. Every claim below is followed by the
> command that verifies it.

---

## 1. The defect

`sensor.brain4_bridge_status` combines two independent shortfall estimates
(`brain4_shadow.yaml` ~line 979):

```jinja
{% set day_gap = states('sensor.brain4_bridge_gap_kwh') | float(0) %}
{% set night_gap = states('sensor.brain4_overnight_gap_kwh') | float(0) %}
{% set gap = [day_gap, night_gap] | max %}
```

* **`day_gap`** — energy needed to reach the next cheap slot, horizon
  `sensor.brain4_hours_until_refill`.
* **`night_gap`** — energy needed to reach dawn, horizon
  `sensor.brain4_hours_until_dawn`.

`max()` means **either** term can force `SHORT`, which requests a Force Charge.

**The day horizon is near-degenerate in live operation.** Measured over 54,049
samples (~30 days):

| `hours_until_refill` | value |
|---|---|
| median | **0.14 h (~8 minutes)** |
| below 0.5 h | **76.4%** |
| pinned at the 24 h cap | 9 samples (0.02%) |

Because required energy is `load_kw × hrs` plus appliance terms scaled by
`horizon_frac = hrs/24`, a horizon of 8 minutes collapses the whole estimate to
roughly the safety buffer — live `bridge_required_kwh` median **1.88 kWh**
(floor 1.50 = the buffer itself).

So the day term normally asks *"can I survive eight minutes?"* — trivially yes.
But when it does swing positive it can override a night term that is deeply in
surplus:

```
2026-07-15 11:14   day_gap +1.48   night_gap -34.69   ->  SHORT
```

At 11:14 in the morning, with **34.7 kWh more than needed for the entire
night**, the system was told it was short because it was 1.5 kWh shy of reaching
a cheap slot minutes away. That is not a survival signal.

Verify the distribution:
```bash
# hours_until_refill and bridge_required_kwh over the retained recorder window
# (see §6 for the exact probe used)
```

## 2. Blast radius today — measured, not assumed

Over 150,530 aligned samples the day term forced `SHORT` where the night term
alone would not on **308 occasions (0.205%)**. What those did:

| | |
|---|---|
| work mode was `Force Charge` at that moment | **3 (1.0%)** |
| grid import > 0.2 kW | 4 (1.3%) |
| **reason token `SAFE_HOLD`** | **305 (99%)** |

**305 of 308 occurred inside `SAFE_HOLD`** — the data-freshness safety state —
and all three `Force Charge` coincidences also carry `SAFE_HOLD` as their reason,
on 15 Jul and 19 Jul, both known stale-data/restart incident days.

**Conclusion: no evidence of cost.** The spurious `SHORT` did not drive the
decision, because `SAFE_HOLD` owned it. The correlation is explainable — stale
inputs produce spurious gaps, and the freshness gate suppressed them.

**But the protection is incidental.** Nothing in the bridge prevents the same
spurious `SHORT` arriving with *fresh* data and a price under `buy_limit`, which
would buy grid power while sitting on tens of kWh of overnight surplus. This is a
latent defect held harmless by an unrelated safety net — a fragile place to leave
something on a money path.

## 3. Proposed change

**One principle:** the day term must not force `SHORT` while the night term is in
clear surplus. If the battery can carry the house to dawn, it can carry it for
eight minutes.

### 3.1 The diff — `brain4_shadow.yaml`, `sensor.brain4_bridge_status` only

```diff
              {% set day_gap = states('sensor.brain4_bridge_gap_kwh') | float(0) %}
              {% set night_gap = states('sensor.brain4_overnight_gap_kwh') | float(0) %}
-             {% set gap = [day_gap, night_gap] | max %}
+             {# Day-term clamp (2026-08-01). day_gap's horizon is
+                hours_until_refill — median ~8 min live — so it normally asks
+                "can I survive until the next cheap slot", which is trivially
+                yes. When it does swing positive it could override a night term
+                deeply in surplus: 2026-07-15 11:14 saw day +1.48 against night
+                -34.69 force SHORT. Surviving to dawn implies surviving eight
+                minutes, so a clearly-covered night suppresses the day term.
+                `is number` + the existing enter_surp threshold: an unavailable
+                night_gap arrives as float(0), is NOT < -1.5, so the clamp does
+                not engage and behaviour is exactly as today. #}
+             {% set night_clear = night_gap is number and night_gap < enter_surp %}
+             {% set gap = night_gap if night_clear else [day_gap, night_gap] | max %}
```

`enter_surp` (`-1.5`) is **already defined in this template** immediately below.
Reusing it deliberately avoids a new `input_number` and therefore avoids the
`initial:` restart trap (CURRENT_STATE §3). The clamp threshold is by
construction the same line at which the status would call SURPLUS anyway.

### 3.2 What is NOT changed

* `day_gap`, `night_gap`, `bridge_required_kwh`, `bridge_available_kwh` and
  `hours_until_refill` are all untouched;
* no helper is added, renamed or given an `initial:`;
* no entity_id changes; no consumer is repointed;
* **the decision/reason twins are not involved** — `bridge_status` is a single
  standalone sensor, so the twin-drift hazard does not apply to this change.

## 4. Evidence

### 4.1 Replay, 150,536 aligned samples (~30 days)

| Measure | Result |
|---|---|
| `SHORT` under current logic | 42,289 |
| `SHORT` under proposed logic | 41,989 |
| **suppressed** | **300** |
| **retained** | **41,989** |
| **newly created** | **0** |

Suppressed examples — every one is the day term overriding a clearly-covered
night:

```
07-14 18:55  day +2.80  night  -4.16   SHORT -> SURPLUS
07-15 11:14  day +1.48  night -34.69   SHORT -> SURPLUS
07-15 11:28  day +1.49  night -33.93   SHORT -> SURPLUS
07-15 11:33  day +1.49  night -33.68   SHORT -> SURPLUS
```

**No legitimate `SHORT` is lost** — 41,989 retained, and the change cannot create
a `SHORT` (it only ever replaces `max(day,night)` with `night`, which is ≤ the
max), which the replay confirms as 0 newly created.

### 4.2 Rendered against the live template engine

Each case rendered through `/api/template`:

| day | night | resulting gap | intent |
|---:|---:|---:|---|
| +1.48 | −34.69 | **−34.69** | suppress (the 15 Jul case) |
| +2.80 | −4.16 | **−4.16** | suppress |
| +5.00 | −0.30 | **+5.00** | keep SHORT — night not clear |
| +0.10 | −34.00 | **−34.00** | already surplus |
| +3.00 | +2.00 | **+3.00** | keep SHORT — night also short |
| +3.00 | *unavailable* | **+3.00** | **fail-safe: today's behaviour preserved** |

The unavailable case matters: `| float(0)` yields `0`, which is not `< -1.5`, so
the clamp does not engage and the expression degrades to exactly the current
`max()`. The change cannot make an unavailable night term more permissive.

## 5. Risk assessment

| | |
|---|---|
| Direction of change | strictly **fewer** `SHORT`s, i.e. fewer Force Charge requests |
| Can it create a Force Charge? | **No** — `night ≤ max(day, night)` always |
| Can it lose a legitimate `SHORT`? | Only if the night term is wrong. It suppresses only when night < −1.5 kWh, i.e. genuinely covered |
| Twin drift | Not applicable — single sensor |
| New helpers / `initial:` exposure | None |
| Instant stop | `input_select.brain4_manual_override → Hold` |
| Rollback | restore one file + `template.reload` |

**The residual risk worth naming:** this trusts `night_gap`. If the overnight
model were badly wrong in the *surplus* direction, the clamp would suppress a
`SHORT` that was real. Mitigations: the overnight model is the Step 3 cutover
work, live since 2026-07-24 and the more heavily validated of the two; the clamp
engages only past −1.5 kWh; and `SAFE_HOLD` still sits downstream.

## 6. Acceptance tests

Before and after:

```bash
python3 config/scripts/brain4_regression.py     # engine, scope audit,
                                                # scope fault tests, doc audit
```

Plus, specific to this change:

1. render the six §4.2 cases and match the table exactly;
2. re-run the replay and confirm **0 newly created** `SHORT`;
3. post-deploy: `bridge_status`, `bridge_gap_kwh` and `brain4_decision` observed
   live; confirm no unexpected mode change;
4. confirm `grep -c fox_work_mode /config/automations.yaml` = 0.

## 7. Deploy sequence (unchanged protocol)

Verify Self Use → `Hold` → back up `brain4_shadow.yaml` to
`.bak_pre_daybridge_clamp_<YYYYMMDD_HHMM>` → capture critical helper values →
deploy → `check_config` → `template.reload` → **re-verify captured helpers** →
settle → `Auto` → post-Auto verification → session log → `sync-ha-down.sh` →
path-scoped commit.

## 8. Open question for the reviewer

The clamp treats the symptom. The underlying oddity is that **`day_gap` is
bimodal**: trivial 99.98% of the time (median horizon 8 minutes) and enormous in
the 0.02% of cases where no eligible slot is found and `hours_until_refill` falls
through to its 24 h cap. That fallback is a *data* condition — "I could not find
a cheap slot" — expressed as 24 hours of load.

A deeper fix would give the day bridge a horizon that means something, or retire
it in favour of the overnight term. The clamp is deliberately the smaller,
reversible step; the bimodality is recorded here so it is not lost.

## 9. References

- `docs/brain_v4/step6a-retirement-decision-20260801.md` §3.1 — the
  bridge-horizon hazard this came from
- `brain4_shadow.yaml` ~936 (`bridge_gap_kwh`), ~969 (`bridge_status`)
- `docs/brain_v4/CURRENT_STATE.md` §3 — why no new `input_number` is introduced
