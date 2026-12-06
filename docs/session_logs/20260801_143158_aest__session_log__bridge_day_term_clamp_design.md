# Session log: bridge day-term clamp — design + diff submitted for review

**AI-WRITE-SYNC:** `cinnabar-lorikeet-anvil-5093`
**Observed predecessor marker:** `copper-kookaburra-vista-2048` (commit `2e3ac15`)

**When:** 2026-08-01 AEST
**Scope:** analysis + one design document + one replay script. **No live
decision, actuator, helper, template or work-mode path changed.** Read-only
characterisation throughout; the proposed diff is NOT applied.

## Why this exists

Retiring Step 6a left one finding alive: `hours_until_refill` answers "when does
cheap energy START", not "how long must the battery survive". Rich asked how the
real hazard gets addressed. This is the characterisation and the resulting
proposal.

## Finding 1 — the hazard is already live, not a Step 6a artifact

54,049 samples over ~30 days of the **currently running** v3 system:

* `hours_until_refill` median **0.14 h (~8 minutes)**; below 0.5 h **76.4%** of
  the time; pinned at the 24 h cap only 9 times (0.02%).
* `bridge_required_kwh` median **1.88 kWh** against a 1.50 kWh safety floor.

The day bridge therefore normally asks "can I survive eight minutes?", which is
trivially yes. Step 6a would not have introduced this — it would have made an
already-degenerate quantity exactly zero slightly more often.

What actually provides overnight protection is a different sensor:
`brain4_overnight_required_kwh` keyed to `hours_until_dawn` (live: 10.3 kWh over
17.11 h).

## Finding 2 — it changes real decisions, rarely, and looks wrong when it does

`gap = max(day_gap, night_gap)`, so either term can force `SHORT`. Over 150,530
aligned samples the day term forced `SHORT` where night alone would not on
**308 occasions (0.205%)** — including:

```
2026-07-15 11:14   day +1.48   night -34.69   -> SHORT
```

34.7 kWh of surplus for the whole night, declared short over 1.5 kWh needed to
reach a cheap slot minutes away.

## Finding 3 — no measurable cost, but the protection is incidental

Of those 308: `Force Charge` at that moment **3 (1.0%)**, grid import > 0.2 kW
**4 (1.3%)**, and reason token **`SAFE_HOLD` in 305 (99%)** — including all three
Force Charge coincidences, on 15 and 19 Jul, both known stale-data incident days.

**The spurious `SHORT` never drove the decision; `SAFE_HOLD` owned it.** The
correlation is explainable: stale inputs produce spurious gaps and the freshness
gate suppressed them.

**But that is an unrelated safety net doing the work.** The same spurious `SHORT`
with fresh data and a price under `buy_limit` would buy grid power while sitting
on tens of kWh of overnight surplus. Latent, not harmless-by-design.

## Proposal (NOT applied)

`docs/brain_v4/bridge-day-term-clamp-design-20260801.md` — one expression in
`sensor.brain4_bridge_status`: the day term may not force `SHORT` while the
night term is in clear surplus, because surviving to dawn implies surviving eight
minutes.

Reuses the `enter_surp` (−1.5) constant already defined in that template, so **no
new `input_number` and no `initial:` restart exposure**. Single standalone sensor,
so the decision/reason twin hazard does not apply.

### Evidence attached to the proposal

Replay over 150,536 samples: **300 suppressed, 41,989 retained, 0 newly
created.** The change can only ever replace `max(day,night)` with `night`, which
is ≤ the max, so it is structurally incapable of creating a `SHORT`; the replay
confirms it.

Six cases rendered through the live template engine, including the fail-safe:
an unavailable `night_gap` arrives as `float(0)`, is not `< -1.5`, the clamp does
not engage, and behaviour is **exactly as today**.

### Named residual risk

The clamp trusts `night_gap`. If the overnight model were badly wrong in the
surplus direction it would suppress a real `SHORT`. Mitigations: that model is
the Step 3 cutover work, live since 24 Jul and the better-validated of the two;
the clamp engages only past −1.5 kWh; `SAFE_HOLD` remains downstream.

### Open question left for the reviewer

The clamp treats the symptom. `day_gap` is **bimodal** — trivial 99.98% of the
time, enormous in the 0.02% where no eligible slot is found and the horizon falls
through to its 24 h cap. That fallback is a data condition expressed as 24 hours
of load. A deeper fix would give the day bridge a meaningful horizon or retire it
in favour of the overnight term. Recorded so it is not lost.

## Artifacts

* `docs/brain_v4/bridge-day-term-clamp-design-20260801.md` (added to the audit
  parity set)
* `scripts/bridge_day_term_replay.py` — the replay behind the §4.1 numbers
* Probes used for findings 1-3 were run read-only inside the core container and
  removed; the replay script is retained as the reproducible one.

## Validation

`brain4_documentation_audit.py`: **PASS**. Canonical/mirror md5 parity confirmed
for the new design document. Live posture unchanged throughout: `Self Use`, v3
feeding control, Brain4 armed and sole work-mode writer.
