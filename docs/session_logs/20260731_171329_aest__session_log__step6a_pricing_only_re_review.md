# Session log: Step 6a pricing-only re-review

**When:** 2026-07-31 17:13 AEST
**Reviewed commit:** `8694d2f25d1c577c8076ebd26ed871be15d61c65`
**Observed predecessor AI-WRITE-SYNC:** `cobalt-wattle-meridian-4409`
**AI-WRITE-SYNC:** `crimson-gum-aurora-5826`
**Outcome:** pricing-only shadow `PASS_WITH_NOTES`; promotion approval
withheld. Whole-path Step 6a remains `NO-GO`.

## Protocol

The predecessor marker was read from both commit `8694d2f` and the latest live
session log before the first repository write. The new marker was declared to
Rich and searched across the repository; it was unique. This review, canonical
and mirror handoff updates, live session log and commit use the same marker.

The Home Assistant best-practices protocol was applied to the safety-critical
refactor review: consumer discovery, fail-closed availability/freshness,
native trigger/template behaviour, configuration validation and live isolation
were checked before accepting the shadow.

## Scope and actions

- inspected every change in `8694d2f`;
- reviewed the pure engine, Python recorder reference, Jinja candidate, package
  wiring, tests and Step 6a documents;
- ran all 133 engine tests, Python compilation, scope/consumer searches,
  canonical/mirror parity and the documentation audit;
- reran the full-July replay with current-price age supplied;
- verified deployed hashes, direct reference execution, live candidate/reference
  states, v3/v4 isolation, HA configuration, repairs, logs and the latest apply
  trace;
- wrote the detailed pricing-only re-review and corrected `START_HERE.md` and
  `CURRENT_STATE.md` in both documentation trees;
- added the new review pair to the documentation audit parity set so future
  canonical/live drift fails the audit;
- copied the mirror documents and this log to live `/config/docs`.

No Brain4 logic, automation, helper, integration, dashboard, selector, decision
or actuator was changed. No reload or restart was required because this
transaction changed documentation only.

## Review findings

### P1 — scope protection is not configuration-aware

The engine fixture proves the July 17 arithmetic counterexample, but the test
imports only the pure engine. It cannot detect YAML consumer repointing or prove
that bridge recovery remains isolated from pricing-only outputs. A repo-level,
comment-insensitive configuration/consumer test is required before promotion.

### P1 — cutover documentation is not executable

The proposed trigger list omits
`input_number.brain4_forecast_max_age_min` and
`input_number.brain4_data_max_age_min`, even though the deployed shadow
correctly triggers on both. Earlier design sections also contradict the later
accepted whole-path blocker. The handoff summaries are corrected here; the
detailed design still needs a single coherent pricing-only contract.

### P2 — Python current-price fault parity

The Python surface uses the last usable current-price row by default, so a
currently unavailable price can remain apparently valid until its age limit.
The Jinja candidate fails immediately through `has_value()`. Align the
reference with actual-latest-state handling and add a fault-surface test.

## Validation evidence

- engine: **133 passed, 0 failed**;
- full-July replay: 1,465 samples, zero price-age coverage failures;
- known whole-path counterfactual: one lost request among 27 natural
  `BRIDGE_SHORT` samples, unchanged;
- Python compilation: pass;
- documentation audit before write: **PASS**, 63 helpers / 218 references;
- candidate/reference consumer isolation: clean;
- source/live file hashes before write: exact for all reviewed Step 6a
  artifacts;
- direct Python surface: `status: ok`, `coverage_ok: true`,
  `price_fresh: true`, `feeds_decision: false`;
- live Jinja v4: 0.1833, all gates true, no overlap conflict,
  `feeds_decision: false`;
- v3 replacement: 0.1814 and still feeding live decisions;
- HA configuration: valid; repairs: none; matching replacement errors: none;
- Brain4/inverter: `Self Use`; latest apply trace finished normally with no-op
  because the requested mode already matched.

## Command recovery

The first attempt to locate the newest live session log used GNU
`find -printf`; the HA host provides BusyBox `find`, which does not support that
option. No write occurred. The check was rerun with `ls -1t` and the latest log
and predecessor marker were confirmed.

The first local documentation-context command ran from `/Users/rich`, one level
above the repository, and returned “not a git repository” plus missing paths.
No write occurred. The repository was resolved to
`/Users/rich/HomeAssistant` and the command was rerun successfully.

## Required next actions

1. Keep v3 live and Step 6a shadow-only.
2. Add the configuration-aware scope/consumer regression test.
3. Reconcile the detailed pricing-only cutover contract, complete trigger list,
   exact consumers, rollback and acceptance tests.
4. Fix Python current-price unavailable-state parity and test it.
5. Re-run regression, audit, configuration, replay and live isolation evidence
   before requesting explicit cutover approval.
6. Keep whole-path Step 6a blocked until a distinct bridge recovery horizon
   preserves all 27 recorded recovery requests.
