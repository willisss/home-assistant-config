# Step 6a final promotion review — 2026-08-01

**AI-WRITE-SYNC: copper-kookaburra-vista-2048**

Reviewed commits: `86a016246fec20aecf2cd04094ceedb611862683` and
`cb76c8f270b59ccacff99ee26ecb6278896f04f7`. The newest predecessor marker was
confirmed as `tawny-frangipani-quartz-8890` in both git and the newest live
session log before this review began.

## Binary decision

| Scope | Decision | Meaning |
|---|---|---|
| Current deployed v3 controller and isolated Step 6a shadows | **PASS** | Healthy, isolated and safe to leave running. |
| Step 6a pricing-only promotion | **FAIL** | Do not repoint any consumer; keep v3 live. |
| Whole-path Step 6a promotion | **FAIL / NO-GO** | The previously reproduced bridge-recovery regression remains unresolved. |

The overall requested promotion decision is therefore **FAIL**. This review
changes documentation only. It does not change a helper, decision, automation,
actuator or live replacement-price consumer.

## Blocking findings

### P0 — the proposed money-path cutover has not been implemented

The two files named by the cutover contract are unchanged from the prior review:
`brain4_economics.yaml` and `brain4_shadow.yaml`. There is no `gate_ok` assignment
in either file. Both decision/reason twins still define `arb_buy_ok` and
`ev_protect` without the Step 6a Boolean coverage gate, and
`replacement_risk_acceptable` is still based on the v3 source. The fault-path
harness consequently reports all four structure checks as failed.

This is the correct safe pre-cutover state, but it cannot receive a promotion
PASS. The live source remains `sensor.brain4_expected_replacement_price`.

### P1 — the rendered harness does not render the actual consumer templates

`brain4_faultpath_proof.py` says it renders the actual decision, reason and risk
templates. It does not. It reads the YAML only for regex structure counts. The
rendered gate probe is a newly constructed `gate_ok` expression, and the outcome
probe constructs three synthetic variables:

```jinja
{% set can_sell = gate_ok and true %}
{% set arb_buy_ok = gate_ok and true %}
{% set ev_protect = gate_ok and true %}
```

The five named fault cases differ in a `reason` field that is never consumed;
they are five labels around the same false-Boolean probe. The risk structure
check is also only `"gate_ok" in econ`, across the entire economics file rather
than the `replacement_risk_acceptable` definition. A future `19 passed` result
from this implementation would therefore not prove that the real decision and
reason twins, or the real risk sensor, fail closed.

The harness must extract or otherwise render the actual deployed candidate
templates and inject each real failure mode at its real boundary.

### P1 — the scope audit still has a recursive-include false-pass

An isolated reproduction changed the root to:

```yaml
script: !include review_parent.yaml
```

The included parent then contained:

```yaml
brain4_nested_probe: !include fragments/brain4_nested_probe.yaml
```

The nested fragment defined a valid script whose service data referenced
`sensor.brain4_replacement_v4_shadow`. The current scope audit printed:

```text
active surfaces inspected (unique resolved paths): 47
PASS: Step 6a scope invariant holds
```

The forbidden reference was present in the fragment. The resolver follows
includes found in root `configuration.yaml`, but not file includes found inside
an included YAML file. This is a concrete false-pass on an active HA surface.
The discovery layer is not fail-closed until it resolves the include graph
recursively, with cycle detection, root confinement and an explicit failure for
unresolvable declared includes.

The existing test named `missing include target does not crash the audit`
expects exit zero. That is also too permissive for a promotion invariant: an
explicit active include that cannot be inspected is unverifiable and should
block promotion.

### P1 — the proof cannot run in the normal regression execution context

Running the proof inside the Home Assistant Core container, the context used by
the normal regression invocation, produced `0 passed, 19 failed`: every render
was rejected with `401 Unauthorized`. Running it from the SSH add-on produced
the predecessor's expected pre-cutover result, `15 passed, 4 failed`.

The proof is deliberately excluded from `brain4_regression.py`, so the normal
local and live green regression does not enforce it. Authentication/execution
must be made deterministic and the genuine consumer proof must become a required
green regression stage before promotion.

## Evidence that the current deployment remains safe

- Core `2026.7.3`, Supervisor `2026.07.5` and HAOS `18.1` reported healthy and
  supported; configuration validation passed and Repairs was empty.
- Brain4 was armed, shadow mode was off, override was `Auto`, operational data
  was fresh and there were no Brain4 system errors.
- The live decision was `Self Use`; the latest apply trace was a safe no-op
  because requested, current and applied modes already matched.
- The v3 replacement price remained the decision source. Both Step 6a shadows
  reported coverage true/reason `ok` and `feeds_decision: false`.
- Repository and live hashes matched for the two reviewed audit scripts, the
  new proof harness and both proposed cutover files.
- The normal regression passed locally and live: 139 engine/surface checks,
  the current scope invariant, 18 scope-audit tests and the documentation audit.
  These successes do not waive the blockers above.

The engine/control packages did not change in the two reviewed commits, so the
full-July replay was not repeated. Its prior result remains applicable: 1,470
samples, 27 natural `BRIDGE_SHORT` Force Charge samples and one lost whole-path
recovery request if refill-start semantics are reused by the bridge.

## Exact gate for a future PASS

1. Make active YAML discovery recursive and fail-closed, with cycle detection,
   root confinement, missing-target failure and the nested-file reproduction as
   a committed regression.
2. Implement the exact reviewed two-file/three-consumer pricing cutover; make the
   strict Boolean coverage gate visible in both decision/reason twins and the
   replacement-risk consumer.
3. Replace the synthetic renderer with tests of the actual candidate decision,
   reason and risk templates under each real fault injection.
4. Fix the proof's execution/authentication context and require it in the normal
   regression only when every meaningful proof passes.
5. Re-run configuration validation, strict repo/live parity, live isolation,
   traces and rollback checks. Whole-path promotion additionally requires zero
   lost bridge-recovery requests across the replay corpus.

Until all five gates are evidenced, the operating instruction is unchanged:
**keep v3 live; keep Step 6a isolated; do not promote.**
