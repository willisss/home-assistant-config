# Brain4.1 — Tranche (parcel) Cost-Basis Design

> **Naming note (2026-07-19): this is NOT a FIFO model.** The title previously
> read "Tranche (FIFO/parcel)", which is misleading — FIFO (oldest-first) was
> explicitly **considered and rejected** in §4/§10 because "oldest ≠ cheapest"
> and it can consume cheap midday solar ahead of an older expensive parcel.
> What is actually implemented is **cost-ordered**: self-use discharge takes
> **most-expensive-first**, sell discharge takes **cheapest-first**
> (`brain4_ledger.py`: `sorted(tranches, key=lambda t: t["cost"], ...)` — sorted
> by cost, never by arrival time). The old title caused a real misidentification
> when searching for this component.

Status: **SHADOW (Phase 1) DEPLOYED 2026-07-15.** Decisions locked at the
recommended values (self-use = most-expensive-first, sell-bar = cheapest-
tranche *pending shadow*, spread/friction 3c/3c, JSON+Python, 3–5 day
shadow). The engine computes in parallel; the live sell bar is still the
blended basis. Do NOT flip DECISION 2 until the shadow comparison passes.
Author: design session 2026-07-15 (Opus)
Scope: replaces **only** the cost-basis subsystem and its sell-side consumers.
Bridge/refill model, buy-side logic, EV/HW gating, pre-charge, and actuation
are unchanged. This is a Brain4 **feature increment (4.1)**, not a Brain5
rewrite.

---

## 1. Problem

Today's cost basis is a single blended weighted average:

```
cost_basis = stored_cost_total / costed_energy_kwh
```

Every kWh in the battery is treated as having the *same* cost = the running
average. A battery holding 30 kWh of 3c solar plus 10 kWh of 20c emergency
morning grid shows a blended basis of ~7.25c, so the sell bar becomes:

```
7.25c / 0.88 (rte) + 3c (friction) + 3c (spread) = 14.9c
```

That bar blocks a 10c export **even though 30 kWh of genuinely 3c energy is
sitting in the battery**. The user's intuition is correct: *if energy was
bought at <5c or is free solar, it should be sellable at 10c for a profit.*
The blended model structurally cannot express "sell the cheap parcel while
the expensive parcel waits."

Live values at design time (recorder-confirmed):
`cost_basis 7.82c → break_even 11.89c → required_sell 14.89c`; the 11.89c
break-even alone (before spread) already exceeds a 10c sale, and today's
Force Charge history was mostly 3–9c with 2–3 legitimate 18–21c morning
buys — exactly the mix that a blend smears together.

## 2. Goal

Track battery energy as a list of **tranches** (parcels), each with its own
`(kwh, cost_per_kwh)`, so the model can answer:

- *What is the cheapest energy currently stored?* → drives an honest, lower
  sell bar when cheap energy exists.
- *How many kWh can I profitably export at price P right now?*
- *What does the remaining energy cost after I sell the cheap parcels?*

## 3. Data model

A ledger = ordered list of tranches:

```json
[
  {"kwh": 28.4, "cost": 0.031, "born": 1784100000},
  {"kwh": 9.2,  "cost": 0.198, "born": 1784050000}
]
```

Derived quantities (all recomputed from the ledger, never stored
independently):

| Quantity | Formula | Replaces / adds |
|---|---|---|
| `total_kwh` | Σ kwh_i | (reconcile target) |
| `blended_basis` | Σ(kwh_i·cost_i)/total_kwh | **backward-compatible** with today's `cost_basis_per_kwh` |
| `cheapest_cost` | min(cost_i) | **new** — drives the sell bar |
| `sellable_kwh(P)` | Σ kwh_i where cost_i ≤ P·rte − friction − spread | **new** — advisory |
| `dearest_cost` | max(cost_i) | diagnostic |

## 4. Attribution rules (the core policy decisions)

When the battery **charges** by ΔkWh: append one tranche
`(Δkwh, marginal_cost)` where `marginal_cost = grid_share·import_price +
solar_share·forgone_feed_in` — identical to today's accrual, just parcelled
instead of averaged.

When the battery **discharges** by ΔkWh, *which parcels leave* depends on
**why** it discharged (determined from the tick's work mode / desired mode):

### 4a. Sell-discharge (Force Discharge or Feed-in First export) → **cheapest-first**
You are deliberately monetising your cheapest stored energy, so the ledger
removes the cheapest tranches first. The remaining energy's basis correctly
**rises** after a sale. This is what makes the accounting honest: the sale
was justified by cheap energy, so cheap energy is what leaves.

### 4b. Self-use discharge (household load in Self Use) → **most-expensive-first** *(recommended — DECISION 1)*
Household load will happen regardless; it is non-discretionary. Cheap solar
parcels have **high option value** (can be sold at a profit *or* self-used);
expensive parcels have **low option value** (can only avoid import). So when
forced to discharge for load, consume the low-option-value (expensive)
parcels first and **preserve cheap parcels for the sell-vs-self-use choice
later**. Because avoided-import value is the same regardless of which
fungible electron powers the fridge, this is genuinely optimal inventory
management, **not** accounting games.

Both rules push the same way: cheap energy is the valued reserve, spent only
on profitable sales or when it is all that remains.

**A pleasant emergent property:** the daily cycle self-cleans. A bad 20c
morning parcel is consumed by that evening's self-use (expensive-first)
before it can pollute the basis — so **no artificial decay/expiry timer is
needed**. Natural battery cycling handles it. (Safety net: a reconcile step,
§6, still bounds the ledger.)

Alternatives for DECISION 1, if you disagree:
- **Pro-rata** (remove equal fraction from every tranche): self-use never
  distorts the cost *mix*, only shrinks it. Cleanest "no games" story but
  depletes cheap energy faster, so fewer profitable sells.
- **FIFO** (oldest-first): simplest/standard, but "oldest ≠ cheapest" and it
  can consume cheap midday solar before an older expensive parcel.

## 5. How the sell decision changes (integration surface — minimal)

Only the break-even basis input changes. Today:

```jinja
effective_sell_break_even = cost_basis_per_kwh / rte + friction
required_profitable_sell_price = effective_sell_break_even + spread
```

Brain4.1 (DECISION 2 — recommended: cheapest-tranche):

```jinja
effective_sell_break_even = cheapest_cost / rte + friction
required_profitable_sell_price = effective_sell_break_even + spread
```

**Nothing else in the decision tree needs to change.** The existing sell
branches already re-evaluate every tick and already gate on
`profitable_sell = sell_now >= required_profitable_sell_price`,
`replacement_risk_acceptable`, `sell_floor` (SoC), and `battery_sell_allowed`.

The elegant consequence: **partial "sell only the profitable parcels" falls
out for free.** FoxESS Force Discharge is a *mode*, not a metered amount —
it exports until the mode changes. As it exports, the ledger drains
cheapest-first (§4a), so `cheapest_cost` climbs tick by tick. When the
cheapest *remaining* parcel no longer clears the bar at the current export
price, `profitable_sell` flips false and the next tick returns to Self Use.
The tick loop *is* the partial-sale mechanism — no kWh arithmetic required in
the decision layer.

The **replacement-risk gate stays fully intact** — it independently guards
against "sell now, buy back expensive later," which cheapest-tranche
basis does not address on its own. This is deliberate: DECISION 2 makes the
bar reflect *what the energy cost*, and the replacement gate keeps guarding
*what refilling it will cost*.

## 6. Reconciliation to SoC (must stay consistent with the 2026-07-15 fix)

Magnitude source of truth remains **SoC × capacity** (yesterday's
counter-mismatch fix), *not* the FoxESS lifetime registers. Each tick:

1. `delta = current_soc_kwh − last_soc_kwh` (same as the fixed cost-basis
   automation).
2. `delta > 0` → append charge tranche (§4).
3. `delta < 0` → consume |delta| per §4a/§4b using the tick's work mode.
4. If `|total_kwh − current_soc_kwh| > drift_threshold` (e.g. 3 kWh):
   **scale every tranche proportionally** to `current_soc_kwh` (preserves the
   cost distribution) rather than a hard re-anchor. Full re-anchor (collapse
   to one tranche at `anchor_basis_cap`, 8c) only on HA restart or operator
   request — same triggers as today's `needs_anchor`.

## 7. Bounding ledger size

- **Merge** adjacent tranches whose cost is within ε (e.g. 0.5c) — an
  afternoon of solar charging otherwise creates dozens of near-identical 3c
  parcels. Merge weight-averages cost.
- **Cap** at ~20 tranches; on overflow, merge the two closest-cost tranches.
- Result: ledger stays small (typically 2–5 tranches) and human-readable.

## 8. HA implementation approach (DECISION 4 — recommended: JSON file + Python)

HA `input_text` maxes at 255 chars — too small for a 20-tranche JSON ledger,
so it is **not** the store. The list logic (append / consume-by-policy /
merge / reconcile) is also miserable and error-prone in Jinja.

**Recommended** (matches the existing `brain4_export_csv.py` +
`command_line` JSON-sensor patterns already in this repo):

```
/config/scripts/brain4_ledger.py     # owns all tranche logic; unit-tested
/config/brain4_ledger.json           # persisted ledger (script-owned)
/config/brain4_ledger_summary.json   # derived values (script writes each tick)
```

- One `shell_command.brain4_ledger_tick` (templated args: soc_kwh, import,
  export, grid_share, mode) invoked by an automation on the **same 5-min +
  SoC-change trigger** as today's cost-basis automation.
- The Python engine: atomic write (temp file + `os.rename`) to survive a
  crash mid-write; reads ledger, applies the tick, writes ledger + summary.
- One `command_line` sensor `cat /config/brain4_ledger_summary.json` with
  `json_attributes: [blended_basis, cheapest_cost, total_kwh, tranche_count,
  sellable_kwh_now, dearest_cost]`.
- The existing `brain4_cost_basis_per_kwh` sensor is re-pointed at
  `blended_basis` (identical value → backward compatible); a new
  `brain4_cheapest_cost` sensor feeds the new break-even.

**Biggest win of this approach:** the tranche engine is plain Python with no
HA dependency, so it gets **unit tests** (the repo already has
`docs/brain_v4/Ground-Up-Model/tests/`). Charge/discharge/merge/reconcile
and both attribution policies can be tested deterministically before a single
byte hits the live host — exactly the discipline that would have caught the
two Jinja bugs we hit this week.

Args carry only non-secret numbers, so command-line logging is fine (unlike
the CSV export, which reads secrets from file specifically to avoid leaking).

## 9. Migration & rollback (shadow-first — strongly recommended)

The project already runs a shadow discipline; use it here:

1. Deploy the ledger engine + sensors **computing in parallel**, but leave
   the decision layer on the **old blended bar**. Seed the ledger from the
   current battery: one tranche at the current blended basis.
2. Run for **3–5 days**. Compare `cheapest_cost`-derived bar vs the live
   blended bar; confirm the ledger reconciles to SoC and stays small;
   confirm the daily self-clean (§4b) actually clears expensive parcels.
3. Only then flip DECISION 2 (point the sell break-even at `cheapest_cost`).
4. Rollback at any stage = re-point one Jinja `set` back to
   `blended_basis`; the engine can keep running harmlessly. Backups of every
   touched file per the existing `.bak_pre_*` convention.

### 9.1 Historical replay evidence (2026-07-20)

`scripts/brain4_ledger_replay.py` now provides a SELECT-only Recorder replay. It
runs the production Python engine locally and refuses non-read-only SQL; reports go
to a temporary local directory and never replace `/config/brain4_ledger.json`.

The golden-period benchmark matched 273 recorded live summaries with zero kWh
error, 100% tranche-count agreement, and at most $0.00001/kWh basis rounding error.
A 30-day replay processed 10,469 ticks with zero SoC/ledger drift and a maximum of
17 tranches. A targeted 3-day replay converged to the same ending state from 4c,
8c, 12c, and historical-basis seeds, supporting the original 3-day minimum for
seed washout **when the live tick is actually running**.

The replay does **not** support cutover on economics: 4,622 five-minute slots
cleared the cheapest-tranche bar while failing the blended bar, but zero cleared
the corrected replacement-cost gate as well. The closest remained 0.2159c/kWh
short. This confirms the caveat in §5: the replacement gate, not the cost-basis
bar, was binding throughout the retained month.

Therefore the replay accelerates model validation but does not waive live
orchestration soak, and it provides no current reason to flip DECISION 2. Keep the
3–5 day live shadow requirement and reassess only if replacement-aware candidates
appear or the economics/design changes.

## 10. Decision points for sign-off

| # | Decision | Recommended | Trade-off if changed |
|---|---|---|---|
| 1 | Self-use attribution | **Most-expensive-first** | Pro-rata = purest "no games" but fewer profitable sells; FIFO = simplest but cheap≠old |
| 2 | Sell break-even basis | **Cheapest-tranche** | Blended = conservative/today's behaviour; cheapest = enables the "sell cheap at 10c" behaviour you asked for |
| 3 | Spread / friction | **Keep 3c / 3c initially** | Per-tranche bar is now honest, so spread *could* drop to ~1c later — tune after shadow period, not now |
| 4 | Storage mechanism | **JSON file + Python** | input_text = simpler but ~8-tranche cap; pure-Jinja = no tests, high bug risk (rejected) |
| 5 | Shadow period before flip | **3–5 days** | Skipping it puts an untested cost model directly on live money |

## 11. Effort & risk (honest)

- **Net new code:** ~150–250 lines of tested Python + ~40 lines of YAML
  (1 shell_command, 1 automation, 1 command_line sensor, 2–3 re-pointed
  template sensors). Removes the blended-only accrual automation.
- **Main risks:** ledger/SoC drift (mitigated by §6 reconcile, reusing the
  proven SoC-delta source); file-write atomicity (mitigated by temp+rename);
  a persistent expensive parcel (mitigated by §4b self-clean + reconcile).
- **Debugging surface** genuinely grows vs a scalar basis — but the Python
  unit tests and the human-readable ledger JSON offset most of that.
- **What this does NOT touch:** bridge model, buy side, EV/HW/pre-charge,
  actuation. All the correctness-sensitive decision Jinja stays as-is except
  one break-even input.

## 12. Open question worth your view

Cheapest-tranche selling plus the replacement-risk gate can, on a genuinely
long-solar summer day, sell cheap solar that you'd otherwise have exported
*anyway* as surplus — so 4.1's upside is largest in **shoulder/winter** when
the battery holds a mix of cheap and dear energy and export windows are
marginal (10–19c). In deep summer (near-zero export, near-full battery) it
changes little. Worth confirming you're optimising for the shoulder/winter
case (where this week's bills hurt) before investing in it.
