# Step 6a — retirement decision

**Decision date:** 2026-08-01
**Decision:** **RETIRE.** Step 6a is closed without promotion. `v3`
(`sensor.brain4_expected_replacement_price`) remains the live replacement-price
source indefinitely.
**Decided by:** Rich, after six external review rounds.
**AI-WRITE-SYNC:** `myrtle-compass-ember-6640`

---

## 1. What Step 6a was

A correctness fix to the replacement price — the number that answers *"if I sell
now, what will it cost to buy that energy back?"*

The incumbent v3 template averages Amber's forecast slots **unweighted**. Amber
mixes 5-minute and 30-minute slots, so a brief cheap blip counted as heavily as a
half-hour block, making refills look cheaper than they are. Step 6a weighted each
slot by its **minutes**, because a refill happens over time: at ~9 kW a 5-minute
slot delivers ~0.75 kWh against a ~22 kWh refill.

The analysis was sound. The change is roughly thirty lines.

## 2. Why it is being retired

**Not because it is wrong. Because it is not worth what finishing it costs.**

### 2.1 The measured value is close to nil

From the 30-day replay (1,458 snapshots) and later full-July runs (1,470):

| Measure | Value |
|---|---|
| replacement price delta, median | **+0.0003 /kWh** |
| direction split | 46.6% higher, 44.4% lower — balanced, not a systematic gain |
| snapshots flipping a 30c sell decision | 114 (7.8%) |
| **sells actually executed by the live system, ever** | **0** |

The change improves the accuracy of an input to a decision path that has never
once fired. The tails are real — during price spikes v3 could produce a $0.59
replacement price and a ~$0.74 sell bar — but the practical effect of correcting
that is to prevent an over-conservative bar on a path that is already not
selling.

### 2.2 The completion cost stopped converging

Six review rounds. The first two found genuine, valuable defects. Rounds three
through six were about the **guards around** the change rather than the change:
was the scope audit airtight, did the proof harness render real templates, did it
authenticate the same way in every execution context.

That loop has no natural terminating condition — a guard can always be made
stricter, and each new guard invites review of the guard.

### 2.3 A circular dependency blocked the exit

The review required proof that the real consumers fail closed **before**
cutover. That proof cannot be genuine until the consumers *contain* the gate —
which is the cutover. Every attempt to satisfy it produced a synthetic stand-in,
correctly rejected. Breaking the circle required either deploying to make the
proof real, or stopping. Rich chose to stop.

## 3. What is KEPT — the durable value

This is the majority of what the exercise produced, and none of it depends on
Step 6a shipping.

### 3.1 ⛔ The bridge-recovery counterexample (highest value)

**The most important finding of the entire exercise, and it is a permanent
hazard warning independent of Step 6a.**

`sensor.brain4_hours_until_refill` answers *"when does cheap energy START"*. The
bridge asks a different question: *"how long must the battery carry the house,
and how much reserve must be restored"*. The two coincided only while a refill
was always in the future.

Reusing the pricing refill point as the bridge horizon, at **2026-07-17 13:01
AEST**: horizon 24 h → **0 h**, bridge required **79.5 → 1.5 kWh**, gap +20.0 →
−14.5 kWh, status `SHORT` → **`SURPLUS`** — cancelling a real `BRIDGE_SHORT`
recovery Force Charge at **50% SoC, mid-recovery**. One of 27 natural recovery
samples.

> **Arrival at a cheap interval is the start of replenishment, not proof that
> replenishment is complete.**

**Anyone touching the bridge horizon in future must read this first.** It is
protected by a permanent fixture in
`config/scripts/test_brain4_replacement_engine.py`.

### 3.2 The AI write-sync protocol

`docs/AI_WRITE_SYNC_PROTOCOL.md`, now exercised across nine transactions with
unbroken marker continuity. Durable, and unrelated to Step 6a.

### 3.3 The guard and regression infrastructure

| Artifact | Value after retirement |
|---|---|
| `brain4_scope_audit.py` | Recursive, cycle-safe, root-confined, fail-closed discovery of the **active include graph**. Reusable for any future invariant. |
| `test_brain4_scope_audit.py` | 21 adversarial cases; a worked pattern for testing a guard rather than trusting it. |
| `brain4_regression.py` | Single entry point for engine tests + scope audit + fault tests + doc audit. |
| `brain4_documentation_audit.py` | Parity set expanded; caught a stale "50 of 61 helpers" that was really **46 of 63**. |
| Backup path | Repaired and **proven** — first successful automatic backup since 2026-02-22. |

### 3.4 Lessons banked (each was a real defect, not a hypothetical)

1. **A guard that cannot fail on its own named regression is decoration.** Hit
   three times: a symbol assertion reading no YAML; `len(CONSTANT)` printed as a
   measurement; an empty config root reporting `PASS`.
2. **Test the guard adversarially, or it is a claim about a past session.**
3. **Enumerating surfaces is not deriving them** — `scripts.yaml`, then inline
   `configuration.yaml`, then nested includes: the same class three times.
4. **A stale-but-populated feed passes every "is it there" check.** Freshness
   must be part of validity, and must fail closed when age is unmeasurable.
5. **Preserving an entity_id does not preserve safety** if consumers read the
   numeric state and never inspect the gate.
6. **`bash -lc` prints the MOTD** — captured as a token, every render failed, and
   the negative assertions passed anyway. False passes hide inside test harnesses.

## 4. What is RETIRED

| Artifact | Disposition |
|---|---|
| `sensor.brain4_replacement_v4_shadow` | Retire — remove `brain4_replacement_v4_shadow.yaml` |
| `sensor.brain4_replacement_shadow` + `_age` | Retire — remove `brain4_replacement_shadow.yaml`, `brain4_replacement_shadow.py` (300 s recorder poll, no longer needed) |
| `brain4_replacement_engine.py` + tests | **KEEP** — carries the July 17 fixture and the documented analysis |
| `brain4_scope_audit.py` + tests | **KEEP** — still defends the bridge-horizon invariant, which outlives Step 6a |

### 4.1 Retirement procedure (NOT yet executed — do this deliberately)

This system's history is unambiguous about careless removal: the v1/v2 fossils
left 49 live orphaned entities, and deleting YAML entities leaves **restored
registry ghosts** that later read as broken integrations.

1. `git status` clean, and take a fresh backup first.
2. Remove the two package files; `check_config`; `template.reload` +
   `command_line.reload`.
3. Clean registry ghosts via websocket `config/entity_registry/remove` for
   `sensor.brain4_replacement_v4_shadow`, `sensor.brain4_replacement_shadow`,
   `sensor.brain4_replacement_shadow_age`.
4. Re-run `brain4_regression.py`; update `brain4_scope_audit.py`'s
   `STEP6A_ENTITIES` to an empty tuple (or repoint it at whatever invariant
   replaces it) so the audit does not fail on entities that no longer exist.
5. Confirm `grep -c fox_work_mode /config/automations.yaml` = 0 and Brain4 is
   still sole writer.
6. Session log + path-scoped commit.

## 5. Explicitly NOT retired

**The bridge recovery-horizon problem is real and remains open.** Retiring
Step 6a does not fix it — it means the pricing change that would have *exposed*
it is no longer being made. The live bridge continues to use `hours_until_refill`
exactly as it always has, which is the behaviour that has been running safely all
along. No regression is introduced by stopping.

`sensor.brain4_hours_until_refill` also still cannot report `0.0` when the
current interval is already cheap (it reports the time until the *next* slot's
end). That is a known, documented, unfixed inaccuracy in v3. It has been present
throughout and is not made worse by this decision.

## 6. Next work

**Self-fund sell economics** (`sensor.brain4_self_fund_shadow`, 2026-07-30).
Rich's original question — *can spare capacity pay for the day?* — is still
unanswered, and is blocked on something simpler than Step 6a: the shadow computes
**gross export revenue**, subtracting no tranche cost, round-trip loss, friction
or replacement policy. It answers *"can gross revenue equal today's bill?"*, not
*"can profitable sales self-fund it?"*

Required before it means anything: per-slot, per-tranche **net** contribution;
sellable capacity recomputed at each future slot price rather than the current
one; and `inputs_invalid` / `no_safe_capacity` / `no_ranked_sell_window` /
`uneconomic` split into distinct states.

## 7. References

- `docs/brain_v4/step6a-replacement-minute-weighted-design.md` — full design,
  §13 carries the bridge counterexample
- Review chain: `pending-improvements-review-20260731.md` →
  `pending-improvements-re-review-20260731.md` →
  `step6a-pricing-only-re-review-20260731.md` →
  `step6a-pricing-only-scope-contract-re-review-20260731.md` →
  `step6a-scope-audit-response-re-review-20260731.md` →
  `step6a-final-promotion-review-20260801.md`
- `docs/AI_WRITE_SYNC_PROTOCOL.md`
