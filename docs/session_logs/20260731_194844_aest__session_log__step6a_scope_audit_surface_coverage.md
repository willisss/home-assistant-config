# Session log: Step 6a — scope audit surface coverage, path de-duplication, signature assertions

**AI-WRITE-SYNC:** `sable-orchid-lantern-3364`
**Observed predecessor marker:** `indigo-wallaby-cirrus-9062` (commit `ded1f85`,
`docs/brain_v4/step6a-scope-audit-response-re-review-20260731.md`)

**When:** 2026-07-31 19:48 AEST
**Scope:** guard script + its fault tests. **No live Brain4 decision, actuator,
helper or work-mode path changed.** v3 remains the only replacement price
feeding control; Brain4 stayed `Self Use`, sole work-mode writer.

Markers observed and declared **before** the first repository edit.

---

## Review outcome

Promotion closure `FAIL`. The three predecessor false-passes were accepted as
fixed and committed as tests; the revised two-file/three-consumer contract was
accepted **as a plan**. A new active-surface false-pass was reproduced.

Both findings verified before acceptance.

## P1 — `configuration.yaml` parsed for includes but never audited. FIXED.

`discover_surfaces()` opened `configuration.yaml` only to harvest `!include`
targets and never added the file itself to the scanned set. Home Assistant allows
control-capable integrations inline there, so the reviewer's `rest_command`
referencing `sensor.brain4_replacement_v4_shadow` sat in active YAML while the
audit printed `PASS`.

This is the same shape as the previous round's `scripts.yaml` gap: **I enumerated
the surfaces I happened to think of rather than deriving them.** Fixing one
instance did not fix the class.

Now `configuration.yaml` is audited, not merely parsed. Committed regression:
attack 9 builds exactly the reviewer's inline `rest_command` and asserts both the
non-zero exit **and** the signature `configuration.yaml: references Step 6a
entity`.

## P2 — "60 active surfaces" was 32 unique files. FIXED.

The `packages` directory was seeded directly and then rediscovered through
`packages: !include_dir_merge_named packages`, appended without de-duplication —
all 28 package files scanned twice. Confirmed before fixing: `listed 60,
unique 32, duplicates 28`.

**This is the overstated-diagnostic habit again, one round after I claimed to
have removed it.** The previous round's defect was printing `len(CONSTANT)` as a
measurement; this round's was printing a number inflated by 88%. Both make the
guard read stronger than it is.

Now de-duplicated by **resolved path**, reported as "unique resolved paths"
(live: **46**). File identity is now root-relative rather than basename, so an
included file with a colliding name cannot inherit `OWN_FILES` privileges or
overwrite the selected bridge text.

## Fault tests: signatures, not just exit codes

The harness checked exit codes only, so an unrelated failure could turn a fault
test green while the regression it names went undetected — false confidence of
exactly the kind this guard exists to remove. Every failing case now asserts a
required substring of the audit's output.

Cases added this round: inline `rest_command` in `configuration.yaml`; reported
surface count equals unique `.yaml` files on disk; quoted `!include` target
discovered; nested `!include_dir_merge_list` directory scanned (via `rglob`);
missing include target does not crash or false-pass.

**13 → 18 cases, all passing.**

## Validation

```
[PASS] engine + surface tests           139 passed, 0 failed
[PASS] scope audit (live config)        PASS: Step 6a scope invariant holds
[PASS] scope audit fault tests          18 passed, 0 failed
[PASS] documentation audit              PASS
ALL STAGES PASSED
```

`check_config` valid. Live at close: `sensor.brain4_decision` `Self Use`,
`select.fox_work_mode` `Self Use`, v3 replacement **0.1886 still feeding
control**.

## Status and what remains

Step 6a: **shadow, pricing-only**, promotion still withheld. Per the review's own
gate, still outstanding:

1. **Rendered fault-path proofs** — the contract requires them and they do not
   exist. They must inject stale forecast, stale current price, unavailable
   helper, temporal gap and overlap conflict into the actual candidate and both
   decision twins, and prove no sell, no arbitrage buy, no EV-protect. A render
   of the healthy live state is not that proof. **This is the next piece of work
   and is not attempted here.**
2. Implementing the two-file/three-consumer diff as a reviewable change.
3. Live isolation, parity, config validation, traces and rollback evidence
   rechecked at promotion time.

Whole-path Step 6a remains a separate `NO-GO` until a bridge survival/recovery
horizon retains all 27 recorded `BRIDGE_SHORT` requests. The 2026-07-17 13:01
counterexample is unchanged and reproduces in every replay.

Step 6b unchanged, gated on 6a and its own unmet soak.
