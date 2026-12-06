# Session log: Step 6a — Jinja port of the replacement engine (shadow)

**When:** 2026-07-31 14:19 AEST
**Scope:** new inert shadow template sensor. No live decision, actuator or consumer changed.
**Follows:** `20260731_134515_aest__session_log__step6a_replacement_shadow.md`

## Decision taken (Rich, this session)

Two open questions from the previous log were answered:

1. **Architecture → port the algorithm to Jinja** (not keep the `command_line`
   Python surface). Rationale: `expected_replacement_price` is decision-critical —
   it feeds the sell gate, the replacement-risk gate and `ev_protect`. A
   `command_line` producer would import the ledger's silent-death failure mode into
   that path: a dead producer keeps serving its last good payload and is
   indistinguishable from a live one (that is exactly how the ledger sat frozen
   17–19 Jul while looking healthy). A template sensor has no producer to die — it
   renders from live entity state or not at all.
2. **Sell-bar direction of travel** → to be handled later by tuning, not by
   blocking this work.

## What was built

`/config/packages/brain4_replacement_v4_shadow.yaml` →
`sensor.brain4_replacement_v4_shadow`. Trigger-based template sensor
(state triggers on the six real inputs + `/1` minute + HA start).

**The entire algorithm is computed ONCE**, in a `variables:` entry called `calc`
that returns a dict; every attribute reads from that dict. This is deliberate:
recomputing a template this long per attribute is precisely the duplication that
produced the 2026-07-17 decision/reason mirror drift, where `profitable_sell` used
`float(999)` in one copy and `float(0)` in the other and the diagnostic lied exactly
when it was needed. One computation cannot drift from itself.

Algorithm is identical to the Python reference engine: normalise slots to real
minute boundaries from `start_time`/`end_time` (not `nem_date`), reconstruct the
in-flight interval Amber excludes, refill = now when the current interval is already
at/below `buy_limit`, window `[max(refill, now), refill + window_h]` capped at
`now + cap`, clip → sort by (start, end) → frontier sweep so overlaps contribute no
new minutes, minute-weighted price, `coverage_ok` at 5-min tolerance.

## Verification

**Pre-deploy render.** The `calc` template was extracted and rendered through
`/api/template` BEFORE deployment — the project's standing lesson (the EV dwell-timer
`TypeError` was caught this way, not after). It returned a well-formed dict first try.

**Parity against the reference engine — the test that matters.** Both
implementations rendered at the SAME instant on the same inputs, three consecutive
runs:

| run | python engine | jinja | match |
|---|---|---|---|
| 1 | 0.1894 | 0.1894 | exact |
| 2 | 0.1895 | 0.1895 | exact |
| 3 | 0.1896 | 0.1896 | exact |

Every field matched, not just price: `coverage_ok`, `slots_used` (14), `covered_min`
(180.0), `hours_until_refill` (0.0), `refill_selector` (`current_interval`). The
0.0001 drift between runs is the window sliding with `now()`, tracked identically by
both. This is what establishes the port as faithful to the oracle-tested (71 tests,
mutation-verified) and replay-validated (1458 snapshots) engine.

**Standing verification suite** — all clean:
* YAML parsed with the `!include`-tolerant loader; `check_config` clean.
* `template.reload` only — no core restart, so no `initial:` exposure.
* Isolation: `grep -rn "brain4_replacement_v4"` across all packages +
  `automations.yaml` returns only the file itself.
* No duplicate `unique_id`s.
* Single-writer invariant intact: `grep -c fox_work_mode /config/automations.yaml` = 0.
* Zero errors/exceptions in docker logs post-reload.

## A misleading diagnostic, found and fixed before it could mislead

The first deploy exposed `parity_delta_vs_engine` showing 0.0061 — which reads as
algorithmic divergence but is not. The Python shadow runs every 5 min and reads the
**recorder** (which lags further); the Jinja sensor renders every minute from **live
entity state**. They price different instants, and the window slides continuously.
A parity diagnostic that always shows drift would cry wolf exactly when someone is
debugging a real mismatch — the same failure mode as the 17 Jul lying reason string.

Fixed by surfacing `python_engine_age_min` alongside it, with a comment stating that
the delta is only suspicious while that age is small, and that algorithmic parity was
established by same-instant rendering rather than by this attribute.

(Transient: `python_engine_age_min` read null on the first query after reload,
because the `command_line` age sensor had not yet run its first tick. It populated
to 0.0 on the next scan. Expected, self-resolving, not a defect.)

## Live state at close

| sensor | value |
|---|---|
| `sensor.brain4_replacement_v4_shadow` (new, inert) | 0.1923 |
| `sensor.brain4_replacement_shadow` (python, inert) | 0.1846, age 0.0 min |
| `sensor.brain4_expected_replacement_price` (v3, **live**) | 0.1225 |
| `sensor.brain4_decision` / `select.fox_work_mode` | Self Use / Self Use |

## Status / next — CUTOVER NOT DONE

v3 still feeds every consumer. Nothing repointed. The remaining cutover is a live
economics change and has not been started:

1. `brain4_economics.yaml` — replace the v3 body of
   `sensor.brain4_expected_replacement_price` with the `calc` algorithm, and expose
   `coverage_ok` as an attribute.
2. `brain4_shadow.yaml` — wire the per-consumer fail-safe in **BOTH** twin
   templates (decision ~1170, reason mirror ~1308): on `coverage_ok == false`,
   replacement-risk gate blocks selling, `arb_buy_ok` → false, `ev_protect` → false.
   `str.replace` hits both copies — use targeted edits and re-grep
   (`grep -c "set ev_protect =" == 2`).
3. Deploy per the plan's procedure: verify Self Use → `Hold` → backup → capture
   helper values → deploy → `check_config` → reload → re-verify helpers → settle →
   `Auto` → post-Auto verification → session log.

Replay evidence supporting the fail-safes: `coverage_ok` was TRUE in **1458/1458**
snapshots over 30 days, so they would never have fired spuriously.

Repo: engine, tests, both shadow packages and the shadow script are uncommitted,
on top of the pre-existing 5-day backlog. Commits left for Rich to request, per
repo convention.
