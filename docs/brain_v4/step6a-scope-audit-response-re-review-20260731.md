# Step 6a scope-audit response re-review — 2026-07-31

**AI-WRITE-SYNC:** `indigo-wallaby-cirrus-9062`

**Reviewed commit:** `d04683f2de30ad80d46661c1cc68a7e5cb6e27e7`

**Observed response marker:** `basalt-riverstone-ember-4471`

**Predecessor review:** `7dc8d407ee3aae04f91379d208f124512c47fbbf`

## Outcome

| Surface | Verdict |
|---|---|
| Marker and live-log continuity | **PASS** |
| Current live v3 control path | **PASS — unchanged and healthy** |
| Inert Step 6a shadows | **PASS — isolated** |
| The three false-passes named by the predecessor review | **PASS — fixed and committed as tests** |
| Revised two-file / three-consumer cutover contract | **PASS_WITH_NOTES — logically fail-closed, not applied** |
| Scope audit as promotion authority | **FAIL — new active-surface false-pass reproduced** |
| Pricing-only promotion | **WITHHELD** |
| Whole-path Step 6a | **NO-GO — unchanged bridge-recovery blocker** |

The response is materially better. It fixes the predecessor review's exact
attacks, replaces constant-sized diagnostics with measured values, adds a single
regression entry point, and corrects the dangerous “one file / no consumer
changes” cutover statement. It does not close promotion, because the new scanner
still omits a valid Home Assistant control surface and therefore can certify a
configuration that violates the invariant it claims to defend.

## P1 — `configuration.yaml` is parsed for includes but never audited

`discover_surfaces()` reads `configuration.yaml` only to find `!include`
targets. It never adds `configuration.yaml` itself to the scanned file set.
Home Assistant permits control-capable integrations to be defined inline there.

Reproduced against an isolated copy by adding this valid inline consumer:

```yaml
rest_command:
  brain4_scope_probe:
    url: "https://example.invalid/{{ states('sensor.brain4_replacement_v4_shadow') }}"
```

Then:

```text
python3 config/scripts/brain4_scope_audit.py \
  --config-root /private/tmp/brain4-scope-final-review

active surfaces inspected: 60
...
PASS: Step 6a scope invariant holds
```

That is a concrete violation of the audit's rule:

> no Step 6a pricing output may be referenced outside its own packages

It is also a control-capable surface: `rest_command` can externalise the value
when called. The omission is not a theoretical dynamic-reference limitation;
the forbidden entity ID appears literally in active YAML and the audit simply
does not inspect that YAML.

### Required correction

1. Include `configuration.yaml` itself in the audited set.
2. Add a committed fault test containing a valid inline control consumer.
3. Assert both the non-zero exit and the specific offending relative path, so an
   unrelated failure cannot make the test pass.
4. Re-run against the real repo tree and `/config`.

## P2 — “60 active surfaces” is 32 unique files

The audit seeds `packages/*.yaml`, then discovers the same `packages` directory
again from:

```yaml
homeassistant:
  packages: !include_dir_merge_named packages
```

It appends both lists without de-duplication. Direct inspection:

```text
listed 60
unique 32
duplicates 28
```

All 28 package files are scanned twice. This does not create the P1 false-pass,
but it overstates the discovery boundary and repeats the diagnostic-quality
problem the response says it fixed. The output must report unique resolved
paths. Failure messages and required-file selection should also use repo-relative
paths rather than basenames, so an included file with a colliding name cannot
inherit `OWN_FILES` privileges or overwrite the selected bridge text.

The fault harness currently checks exit codes only. It should also verify the
intended failure signature and add controls for unique-path counts, missing
explicit include targets, quoted include paths, and nested include directories.

## Cutover contract review

The revised contract corrects the material safety defect:

- `brain4_economics.yaml` replaces the producer and gates
  `sensor.brain4_replacement_risk_acceptable`;
- `brain4_shadow.yaml` gates the decision twin and reason twin;
- `arb_buy_ok`, `ev_protect`, replacement/sell branches and sell eligibility
  all close when coverage is not an actual Boolean `true`;
- rollback covers both files.

The proposed Jinja guard is correct on the running Home Assistant template
engine:

```text
good=True; good_is_boolean=True; good_gate=True
missing=None; missing_is_boolean=False; missing_gate=False
```

The contract is therefore accepted as a plan, not as deployment evidence.
Before promotion it still needs the rendered fault-path harness the contract
itself requires. That harness must inject stale forecast, stale current price,
unavailable helper, temporal gap and overlap conflict into the actual candidate
and both decision twins, then prove no sell, arbitrage buy or EV-protect request.
A prose requirement or a render of the current healthy live state is not that
proof.

## Regression and replay evidence

Local and live `/config` regression entry points both reported:

```text
[PASS] engine + surface tests           139 passed, 0 failed
[PASS] scope audit (live config)        PASS
[PASS] scope audit fault tests          13 passed, 0 failed
[PASS] documentation audit              PASS
ALL STAGES PASSED
```

Those results prove the committed cases pass; they do not override the new
adversarial counterexample.

The full-July read-only Recorder replay was rerun through 2026-07-31 19:30 AEST:

- 1,470 samples;
- zero coverage failures;
- 1,052 current-interval refills;
- 18 bridge-status changes under whole-path semantics;
- 27 observed `BRIDGE_SHORT` Force Charge samples;
- one recovery request lost;
- no arbitrage-buy or EV-protect changes;
- one replacement-risk `false -> true` and ten `can_sell false -> true`.

The lost sample remains 2026-07-17 13:01 AEST: horizon `24 h -> 0 h`,
bridge-required `79.5 -> 1.5 kWh`, gap `+20.0 -> -14.5 kWh`, and status
`SHORT -> SURPLUS` at 50% SoC during a real recovery request. Pricing-only and
bridge-recovery horizons must remain separate.

## Live safety evidence at review

- Home Assistant Core `2026.7.3`, Supervisor `2026.07.5`, HAOS `18.1`;
  healthy and supported.
- Configuration check: valid. Repairs: none, including dismissed.
- Brain4 armed `on`; manual override `Auto`; shadow mode `off`;
  `sensor.brain4_data_fresh=True`.
- Decision `Self Use`; FoxESS work mode `Self Use`; latest apply trace was a
  normal no-op because the mode was already correct.
- Live v3 replacement price `0.19`.
- Jinja and Python shadows both `0.19`, `coverage_ok=true`, reason `ok`,
  `feeds_decision=false`.
- No Brain4 or replacement errors were found in the checked system/error logs.
- Repo and live hashes matched for the three new scripts, candidate package and
  mirrored Step 6a design.
- Storage-dashboard search found no Step 6a shadow references. The combined
  automation/script search was partial for YAML-defined objects, so local and
  live YAML scans remain the evidence for those surfaces.

No helper, entity, automation, actuator or work-mode state was changed during
this review.

## Promotion gate

Keep `sensor.brain4_expected_replacement_price` v3 live. Pricing-only promotion
may return for review after:

1. the audit scans `configuration.yaml`, de-duplicates paths and carries a
   committed inline-consumer regression;
2. all scope tests check the intended failure, not only exit code;
3. the exact two-file / three-consumer diff is implemented in a reviewable
   change;
4. rendered fault-path proofs pass for all five gate failures; and
5. live isolation, parity, config validation, traces and rollback evidence are
   rechecked.

Whole-path Step 6a remains a separate `NO-GO` until a bridge survival/recovery
horizon retains all 27 recorded recovery requests.
