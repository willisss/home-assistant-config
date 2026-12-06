# Session log: Step 6a — re-review response, pricing-only scoping, bridge blocker accepted

**AI-WRITE-SYNC:** `cobalt-wattle-meridian-4409`
**Observed predecessor marker:** `silver-banksia-comet-6841` (commit `f74a84c`,
session log `20260731_162051_aest__session_log__brain_re_review.md`)

**When:** 2026-07-31 16:47 AEST
**Scope:** shadow engines + docs. **No live Brain4 decision, actuator, helper or
work-mode path changed.** Brain4 stayed `Self Use`, sole work-mode writer.

**Protocol note:** markers were observed and declared to Rich **before** the
first repository edit this time — the failure recorded in
`20260731_155127_...` is not repeated.

---

## Re-review outcome

`FAIL` for whole-path Step 6a cutover
(`docs/brain_v4/pending-improvements-re-review-20260731.md`, 16:20, reviewing
`fcb8661`). Live v3 healthy and unchanged throughout.

Every finding was **reproduced against source before being accepted**. All held.

## P1 BLOCKER — refill-start semantics can cancel bridge recovery

The full-July replay (1,463 samples) found the material episode my sampling
missed.

**2026-07-17 13:01 AEST** — current interval eligible at $0.11 against a $0.20
limit:

| | v3 path | new refill semantics |
|---|---:|---:|
| refill horizon | 24.0 h | **0.0 h** |
| bridge required | 79.5 kWh | **1.5 kWh** |
| bridge available | 25.22 kWh | 16.0 kWh |
| bridge status | `SHORT` | **`SURPLUS`** |
| decision | `Force Charge` / `BRIDGE_SHORT` | **request lost** |
| battery SoC | 50% | same |

1 of 27 natural `BRIDGE_SHORT` samples. Reproduced locally before accepting.

**Diagnosis (the reviewer's, and it is exactly right — now quoted in the code):**

> *"Arrival at a cheap interval is the start of replenishment, not proof that
> replenishment is complete."*

`hours_until_refill = 0` correctly answers *when cheap energy starts* — right for
a pricing window. The bridge asks *how long must the battery carry the house and
how much reserve must be restored*. The two coincided only while a refill was
always in the future; once the answer can legitimately be 0, the bridge's horizon
collapses to nothing and it concludes it needs no reserve — at 50% SoC,
mid-recovery.

**Why I did not catch this:** my 30-day replay measured replacement price and the
sell bar, not the bridge surface. I flagged the gap in §9 of the design and again
after the first review ("the `BRIDGE_SHORT` gap is still open"), but flagging a
gap is not closing it. The full-July replay was the required evidence and I had
not run it.

### Resolution: Step 6a is scoped to PRICING ONLY

The Jinja candidate already computes its refill internally and never reads
`sensor.brain4_hours_until_refill`, so the bridge keeps its v3 horizon untouched
and **no behavioural change was needed**. What was missing is that the split was
implicit. It is now explicit and defended three ways:

1. a blocking scope banner in `brain4_replacement_v4_shadow.yaml` carrying the
   counterexample with its real numbers;
2. a **permanent regression fixture** asserting both that the refill point is 0.0
   (correct for pricing) AND that using it as a bridge horizon collapses
   79.5 kWh → 0 and flips `SHORT` → `SURPLUS`;
3. a scope guard, comment-insensitive so it cannot cry wolf on its own prose:
   ```bash
   grep -vE '^\s*#' /config/packages/brain4_replacement_v4_shadow.yaml \
     | grep -n "brain4_hours_until_refill"     # must return NOTHING
   ```

**Still owed before any whole-path cutover:** give the bridge its own
survival/recovery horizon (or hysteretic `SHORT` until the reserve gap closes),
then replay all 27 recovery samples with zero lost requests. Deliberately **not
attempted here** — guessing at it would repeat the 2026-07-19 error of fixing the
obvious-looking term before validating the model underneath it.

## P1 — current-price freshness not in the gate. FIXED.

The first pass checked the current price had a numeric value, never its age — yet
that value reconstructs the in-flight interval AND, when at/below `buy_limit`,
decides the refill is now. The live path's protection (`sensor.brain4_data_fresh`,
15 min) is **external to Step 6a**; a gate depending on a guard outside itself is
not a fail-closed contract.

`price_fresh` is now a term in the combined gate in both implementations, aged
against `input_number.brain4_data_max_age_min`, failing closed on
unknown/unparsable age, with `price_stale` as a distinct reason. Both age knobs
added to the Jinja trigger list.

## P1 — Python reference could mask unavailable knobs. FIXED.

`latest()` skipped `unknown`/`unavailable`, so the knob loop read an older good
value and left `inputs_valid = true` while a helper was unavailable *now*.
`latest()` now takes `skip_unusable`; knob validity queries the actual latest row.
Forecast keeps last-good plus its age guard.

## P2 — Python entity dropped the new fields; reason was rewritten. FIXED.

`json_attributes` is an **allowlist** — fields added to the script but not the
YAML are silently dropped, so the payload looked complete by hand while the
entity exposed nothing. All ten validity/overlap fields now listed, with a
warning comment about the coupling. Verified live.

The surface also rewrote every gate failure to `insufficient_coverage`, so a
stale forecast, invalid inputs or a conflicting overlap all reported a coverage
problem that did not exist. It now passes the engine's exact reason through.

## P1 — documentation drift behind a passing audit. FIXED.

The audit passed while the Step 6a design sat at **520 canonical vs 381 mirror**
lines — the mirror missing the entire review response — because that file was
outside `PARITY_FILES`. A document the audit does not watch drifts silently.

`PARITY_FILES` now includes the Step 6a design and both review documents. This
immediately caught a second gap: the round-1 review existed only in canonical.
Both pushed to the box; audit re-run: **PASS**.

Test counts corrected (71 → 133).

## Validation

* engine tests **133/133** (71 → 114 → 133 across two review rounds);
* mutations on the new gates, all caught: price-freshness fail-open **3**;
  drop `price_fresh` from the gate **2**; break the current-interval refill
  (regression fixture) **9**; restored **0**;
* same-instant Python/Jinja parity exact including `price_fresh`;
* `check_config` valid; YAML validated with the `!include`-tolerant loader;
* `template.reload` / `command_line.reload` only — **no core restart**;
* isolation greps empty; scope guard clean; no duplicate `unique_id`s;
* single-writer intact (`grep -c fox_work_mode /config/automations.yaml` = 0);
* documentation audit **PASS** with the expanded parity set;
* zero errors in docker logs;
* live at close: `sensor.brain4_decision` `Self Use`, `select.fox_work_mode`
  `Self Use`, `sensor.brain4_expected_replacement_price` **v3 still live**.

## A bug I introduced and caught by running it

Adding the current-price age knob, I referenced
`input_number.brain4_data_max_age_min` in the shadow script without adding it to
`DEFAULTS` — `KeyError` on every run. Caught because the surface was executed
rather than assumed working. Same class as the ledger's silent death: a producer
that fails still leaves a plausible-looking entity behind.

## Status

Step 6a remains **SHADOW**, now explicitly **pricing-scoped**. v3 feeds every
live consumer; nothing repointed. Whole-path cutover blocked on the bridge
recovery-horizon design and a clean 27-sample replay.

Step 6b unchanged: gated on 6a and on its own unmet soak
(`ranked_zero_eligible_days` 0, needs ≥1).
