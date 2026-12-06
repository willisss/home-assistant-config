# Session log: Step 6a — rendered fault-path proof harness

**AI-WRITE-SYNC:** `tawny-frangipani-quartz-8890`
**Observed predecessor marker:** `indigo-wallaby-cirrus-9062` (commit `ded1f85`)

**When:** 2026-07-31 20:00 AEST
**Scope:** one new proof script. **No live Brain4 decision, actuator, helper,
template or work-mode path changed.** v3 remains the only replacement price
feeding control; Brain4 stayed `Self Use`, sole work-mode writer.

Marker declared before the first repository edit.

---

## What this is

`config/scripts/brain4_faultpath_proof.py` — the rendered fault-path proof the
cutover contract (§8.4) requires and which did not exist. It answers a question
the 139 pure-engine tests cannot: **does the live Jinja that consumes the gate
actually honour it?**

Those are different artifacts. This project has already been bitten by exactly
that gap — on 2026-07-17 the decision template used `float(999)` (fails closed)
while its reason mirror used `float(0)` (fails open), so the diagnostic lied
precisely when someone was debugging a mismatch.

It covers the five contract failure states (stale forecast, stale current price,
unavailable helper, temporal gap, overlap conflict) plus three controls: the
healthy open gate, a missing attribute (`None`), and the truthy string
`"False"`. It renders through `/api/template`; nothing is written.

## Current result — correct for the pre-cutover state

```
[structure] gate present in every required place
    FAIL decision + reason twins both define gate_ok (expect 2)   found 0
    FAIL arb_buy_ok gated in both twins    defined 2, gated 0
    FAIL ev_protect gated in both twins    defined 2, gated 0
    FAIL replacement_risk_acceptable references gate_ok

[rendered] gate semantics                        8/8 ok
[rendered] conservative outcomes when shut       7/7 ok

15 passed, 4 failed
```

The four failures are the point: **the gate semantics are proven correct, and
the wiring is proven absent.** That is precisely the state before the two-file
diff. When the diff lands, all 19 must pass; until then this script is the
objective statement that the cutover is incomplete.

## A false pass I introduced and caught

The first version used `bash -lc` to fetch `SUPERVISOR_TOKEN`. A **login** shell
prints this box's MOTD banner to stdout, so the banner was captured as the
token, every render failed with `Missing expected CR after header value`, and
**every "gate CLOSED" assertion passed anyway** — because an error string is not
`"true"`.

That is a false pass in the proof harness itself: the exact defect class these
proofs exist to eliminate, reproduced inside the tool built to eliminate it.
Fixed two ways: a non-login `sh -c` taking only the last line, and `render()` now
raises `RenderError` on curl failure, API error text or an empty response, with
every call site converting that into an explicit test failure. **An unrenderable
probe proves nothing and must be loud.**

Worth stating plainly: had I not looked at the output closely, this harness would
have reported a clean bill of health while testing nothing at all.

## Not in the normal regression runner yet — deliberate

`brain4_regression.py` still reports ALL STAGES PASSED (139 engine/surface, 18
scope fault tests, scope audit, documentation audit). The fault-path proof is
kept separate **until** the diff lands, because it is currently expected to fail;
wiring a known-red stage into the normal runner would train everyone to ignore
it. It joins the runner as part of the cutover commit, at which point red means
red.

## Status — the cutover diff is NOT done

Remaining, unchanged:

1. `brain4_economics.yaml` — move `sensor.brain4_expected_replacement_price` to a
   trigger-based sensor carrying `calc` (eight inputs, current `triggers:`
   syntax), and gate `brain4_replacement_risk_acceptable` on
   `gate is boolean and gate`;
2. `brain4_shadow.yaml` — gate replacement/sell, `arb_buy_ok`, `ev_protect` and
   sell eligibility identically in **both** twins;
3. run this harness to 19/19, then deploy under
   `Self Use → Hold → backup → check_config → reload → re-verify helpers → Auto`.

**Deliberately stopped short of the diff.** It is the highest-risk edit of the
session — the two most critical files, on the money path, at the end of a long
session. This project's own history is the argument: the 2026-07-17 `str.replace`
deploy silently no-op'd *while the car was charging*, and was caught only by
checking live state afterwards rather than trusting the deploy. That edit
deserves a fresh start and full attention, not the tail of a long day.

Live at close: `sensor.brain4_decision` `Self Use`, `select.fox_work_mode`
`Self Use`, v3 replacement still feeding control, both v4 surfaces inert.
